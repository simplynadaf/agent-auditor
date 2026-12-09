import boto3, json
p = boto3.client("pricing", region_name="us-east-1")
out = {}
for model in ["Nova Pro", "Nova Micro", "Ministral 3 8B", "Claude Haiku 4.5", "Nova Lite"]:
    for it in ("Input tokens", "Output tokens"):
        try:
            r = p.get_products(ServiceCode="AmazonBedrockFoundationModels", MaxResults=50, Filters=[
                {"Type": "TERM_MATCH", "Field": "model", "Value": model}, {"Type": "TERM_MATCH", "Field": "inferenceType", "Value": it},
                {"Type": "TERM_MATCH", "Field": "regionCode", "Value": "us-east-1"}])
        except Exception as e:
            out[f"{model}|{it}"] = str(e)[:80]; continue
        rows = []
        for x in r["PriceList"]:
            d = json.loads(x); ut = d["product"]["attributes"]["usagetype"]
            if any(k in ut for k in ("Batch", "Reserved", "Cache", "Flex", "Priority")): continue
            price = list(list(d["terms"]["OnDemand"].values())[0]["priceDimensions"].values())[0]["pricePerUnit"]["USD"]
            rows.append((ut, price))
        out[f"{model}|{it}"] = rows
print(json.dumps(out, indent=1))
