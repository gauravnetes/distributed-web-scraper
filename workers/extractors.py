from typing import Dict, Any
from selectolax.parser import HTMLParser

class BaseExtractor: 
    @staticmethod
    def extract(html: str) -> Dict[str, Any]: 
        raise NotImplementedError("Extract method must be implemented by subclasses")  
    
class GenericEcomExtractor(BaseExtractor): 
    
    @staticmethod
    def extract(html: str) -> Dict[str, Any]: 
        tree = HTMLParser(html) 
        
        title_node = tree.css_first("h1.product-title, h1, title")
        price_node = tree.css_first(".price, [data-price], span.amount")
        desc_node = tree.css_first('meta[name="description"]')
        
        return {
            "title": title_node.text(strip=True) if title_node else "Unknown Product",
            "price": price_node.text(strip=True) if price_node else None, 
            "description": desc_node.attributes.get("content", "") if desc_node else "",
            "parser_used": "GenericEcomExtractor"
        }
        
    
# specialized for Amazon's unique DOM Structures  
class AmazonExtractor(BaseExtractor): 
    @staticmethod
    def extract(html):
        tree = HTMLParser(html) 
        
        title_node = tree.css_first("#productTitle") 
        price_node = tree.css_first(".a-price, .a-offscreen, #priceblock_outprice") 
        rating_node = tree.css_first("#acrPopover") 
        
        return {
            "title": title_node.text(strip=True) if title_node else "Unknown Amazon Product", 
            "price": price_node.text(strip=True) if title_node else None,
            "rating": rating_node.attributes.get("title", "") if rating_node else "", 
            "parser_used": "AmazonExtractor" 
        }
        
def get_extractor(domain: str) -> BaseExtractor:
    
    if "amazon" in domain.lower(): 
        return AmazonExtractor() 
    
    return GenericEcomExtractor() 
