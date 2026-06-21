import traceback 
import socket 
import httpx
from datetime import datetime, timezone 
from playwright.async_api import async_playwright
from arq.connections import RedisSettings
from selectolax.parser import HTMLParser
from playwright_stealth import Stealth

from core.config import settings
from core.db_postgres import AsyncSesionLocal
from core.db_mongo import get_mongo_db
from models.sql_models import TaskStatus, ScrapeTask 
from models.mongo_models import ScrapedProduct
from workers.extractors import get_extractor


# as we can't use async def in celery as it doesn't uses EventLoop like FastAPI & Motor. It uses Prefork Multiprocessing Model where it clones the Python process & spawn separate heavy OS processes to handle concurrency 

# run 1 / worker 
# initializing persistent db conn when the worker boots
# no conn dropping overhead 

# ctx: context (Python dictionary {} under the hood)
# The context given to the worker process as they continue to perform tasks 
async def startup(ctx): 
    
    print("Starting up ARQ Worker... Initializing DB Pools.")
    ctx['mongo_db'] = get_mongo_db() 
    ctx['worker_hostname'] = socket.gethostname() 
    
    ctx['httpx_client'] = httpx.AsyncClient(
        timeout=httpx.Timeout(15.0), 
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Scraper/1.0"}
    )
    
    # pre-booting playwright 
    playwright = await async_playwright().start() 
    ctx['browser'] = await playwright.chromium.launch(
        headless=True,
        channel="chrome", 
        args=["--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"]
    )
    ctx['playwright'] = playwright
    
async def shutdown(ctx): 
    print("Shutting down ARQ Worker... Cleaning up Network connections.")
    if ctx.get('httpx_client'): 
        await ctx['httpx_client'].aclose() 
    if ctx.get('browser'): 
        await ctx['browser'].close()
    if ctx.get('playwright'):
        await ctx['playwright'].stop() 
    
    
async def execute_scrape_task(ctx, task_id: str, prefer_browser: bool = False): 
    # initial processing through HTTPX + fallback to Playwright 
    
    worker_hostname = ctx['worker_hostname'] 
    mongo_db = ctx['mongo_db'] 
    httpx_client = ctx['httpx_client'] 
    browser = ctx['browser'] 
    
    async with AsyncSesionLocal() as db: 
        from sqlalchemy.future import select 
        res = await db.execute(select(ScrapeTask).filter(ScrapeTask.id == task_id)) 
        task = res.scalars().first() 
        
        if not task: 
            return "Task Not Found" 
        
        task.status = TaskStatus.PROCESSING
        task.worker_id = worker_hostname
        await db.commit() 
        
        print(f"[Worker {worker_hostname}] Dispatched extraction for: {task.url}") 
        
        raw_html = ""
        engine_used = "HTTPX" 
        parsed_title = "Unknown Product" 
        
        
        try: 
            if not prefer_browser: 
                # httpx pathway
                res = await httpx_client.get(task.url) 
                if res.status_code == 200:
                    raw_html = res.text 
                else: 
                    prefer_browser = True
                    
            if prefer_browser or not raw_html:
                # playwright pathway
                engine_used = "Playwright (Stealth)"
                
                context_args = {
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                    "viewport": {"width": 1920, "height": 1080}
                }
                
                if settings.PROXY_URL: 
                    context_args["proxy"] = {"server": settings.PROXY_URL}
                    
                # 1. Create the context
                context = await browser.new_context(**context_args)
                
                # 2. Open the page FIRST
                page = await context.new_page()
                
                # 3. Apply the stealth plugin directly to the PAGE, not the context
                stealth = Stealth() 
                await stealth.apply_stealth_async(page)
                
                # (Notice we removed the manual Sledgehammer script entirely. Let the engine do it natively!)
                
                # 4. Navigate to the target
                response = await page.goto(task.url, wait_until="domcontentloaded", timeout=30000)
                raw_html = await page.content() 
                
                if response and response.status >= 400: 
                    await context.close()
                    raise Exception(f"Bot Protection Triggered! HTTP Status: {response.status}")
                
                if "cloudflare" in raw_html.lower() or "just a moment..." in raw_html.lower(): 
                    await context.close()
                    raise Exception("Cloudflare Captcha Challenge Triggered!") 
                
                await context.close() 
            # faster native HTML parsing via C libraries 
            
            parsed_domain = task.url.split("/")[2] if len(task.url.split("/")) > 2 else "unknown"
            
            extractor = get_extractor(parsed_domain) 
            extracted_data = extractor.extract(raw_html) 
            
            extracted_data["engine_orchestration"] = engine_used
            extracted_data["extracted_at_timestamp"] = datetime.now(timezone.utc).isoformat()
            
            scraped_doc = ScrapedProduct(
                job_id=str(task.job_id), 
                task_id=str(task.id),
                worker_id=worker_hostname,
                domain=parsed_domain, 
                url=task.url, 
                extracted_data=extracted_data, 
                raw_html=raw_html
            )
            
            collection = mongo_db["scraped_products"]
            await collection.insert_one(scraped_doc.model_dump()) 
            
            task.status = TaskStatus.SUCCESS
            task.completed_at = datetime.now(timezone.utc) 
            await db.commit() 
            print(f"[Worker {worker_hostname}] Successfully extracted via [{engine_used}]: {task.url}")
            
        except Exception as e: 
            error_trace = traceback.format_exc() 
            task.status = TaskStatus.FAILED 
            task.error_log = error_trace 
            task.completed_at = datetime.now(timezone.utc) 
            await db.commit() 
            print(f"[Worker {worker_hostname}] Exception caught on path: {task.url}")
            print(f"ERROR TRACE \n {error_trace}\n")
            
# ARQ worker Infra config 

redis_cleaned_url = settings.REDIS_URL.replace("redis://", "")
redis_host_port = redis_cleaned_url.split("/")[0]

if ":" in redis_host_port: 
    redis_host = redis_host_port.split(":")[0]
    redis_port = int(redis_host_port.split(":")[1])
else: 
    redis_host = redis_host_port
    redis_port = 6379
    
class WorkerSettings: 
    functions = [execute_scrape_task] 
    redis_settings = RedisSettings(host=redis_host, port=redis_port) 
    on_startup = startup
    on_shutdown = shutdown 
    max_jobs = 100 