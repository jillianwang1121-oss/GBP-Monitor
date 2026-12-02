"""Non-sensitive preferences persisted in this browser's URL, not a shared file."""
import math
DEFAULTS={'lang':'zh','direction':'sell','amount':10000.0,'mode':'reference','auto':'1','page':'0'}
def normalize_preferences(values):
    result=DEFAULTS.copy()
    for key,allowed in {'lang':('zh','en'),'direction':('sell','buy'),'mode':('reference','strict'),'auto':('0','1'),'page':tuple(map(str,range(7)))}.items():
        if values.get(key) in allowed: result[key]=values[key]
    try:
        amount=float(values.get('amount',10000))
        if math.isfinite(amount) and 1<=amount<=1e9: result['amount']=amount
    except (ValueError,TypeError): pass
    return result
