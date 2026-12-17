import re

AMOUNT = re.compile(r"(?<![\w])\d[\d \u00a0]*(?:[.,]\d{1,2})?\s*(?:₽|руб(?:лей|ля|ль|\.)?)(?![\w])", re.I)

def separate_price_fragments(text):
    removed=[]
    def remove(match):
        removed.append(match.group(0))
        return ''
    return AMOUNT.sub(remove,text), removed
