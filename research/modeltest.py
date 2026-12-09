import boto3, json, time, sys
br = boto3.client("bedrock-runtime", region_name="us-east-1")
models = sys.argv[1:]
prompt = 'Extract claims as JSON list of {"queue":str,"field":str,"value":number} from: "Queue orders-q has 12 visible messages and billing-q has 0." Output only JSON.'
for m in models:
    t=time.time()
    try:
        r = br.converse(modelId=m, messages=[{"role":"user","content":[{"text":prompt}]}], inferenceConfig={"temperature":0,"maxTokens":200})
        txt = r["output"]["message"]["content"][-1].get("text","")[:160].replace("\n"," ")
        print("OK  ", m, round(time.time()-t,1),"s", txt)
    except Exception as e:
        print("FAIL", m, str(e)[:110])
