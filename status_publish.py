"""Publish ONLY aggregate Server DJ health to the website's status.json."""
import argparse, base64, datetime as dt, json, os, socket, sys
from pathlib import Path
import urllib.request, urllib.error

REPO_URL="https://api.github.com/repos/NVusFrost/server-dj-website/contents/status.json"
INSTANCES=(1,2,3)
LIMIT=16*1024*1024
ROOT=Path.home()/"server-dj"
TOKEN_PATH=Path.home()/".config/server-dj-public-status/github-token"

def ask(port,token):
    if port not in (48763,48764,48765,48766):raise ValueError("Unexpected control port")
    with socket.create_connection(("127.0.0.1",port),timeout=4) as c:
        c.settimeout(4)
        c.sendall((json.dumps({"token":token,"action":"status"})+"\n").encode())
        with c.makefile("rb") as stream:
            raw=stream.readline(LIMIT+1)
    if len(raw)>LIMIT or not raw.endswith(b"\n"):raise ValueError("Invalid or oversized response")
    result=json.loads(raw)
    if not isinstance(result,dict) or result.get("ok") is not True:raise ValueError("Control request failed")
    return result

def collect(call,now=None):
    timestamp=(now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    result={"schema":1,"updated_at":timestamp,"bots":[],"unique_servers":None}
    guild_ids=set();complete=True
    try:
        fleet=call(48763)
        rows=fleet["workers"]
        if not isinstance(rows,list):raise ValueError()
        by_instance={int(w["instance"]):w for w in rows}
        if len(rows)!=3 or set(by_instance)!=set(INSTANCES):raise ValueError()
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        by_instance={}
    for i in INSTANCES:
        record={"instance":i,"state":"unknown","servers":None}
        worker=by_instance.get(i,{})
        try:
            if worker.get("running") is False:
                record["state"]="offline"
            elif worker.get("running") is True and int(worker.get("port",0))==48763+i:
                health=call(48763+i)
                if health.get("ready") is False:record["state"]="starting"
                elif health.get("ready") is True:
                    rows=health["guilds"]
                    if not isinstance(rows,list):raise ValueError()
                    ids={str(x["id"]) for x in rows}
                    if len(ids)!=len(rows) or any(not x.isdecimal() for x in ids):raise ValueError()
                    record.update(state="online",servers=len(ids))
                    guild_ids.update(ids)
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            record.update(state="unknown",servers=None)
        if record["state"]!="online":complete=False
        result["bots"].append(record)
    if complete:result["unique_servers"]=len(guild_ids)
    return result

def validate(data):
    if not isinstance(data,dict) or set(data)!={"schema","updated_at","bots","unique_servers"} or data["schema"]!=1:raise ValueError("Unexpected schema")
    if data["updated_at"] is not None:
        stamp=dt.datetime.fromisoformat(data["updated_at"].replace("Z","+00:00"))
        if stamp.tzinfo is None:raise ValueError("Timestamp must be timezone-aware")
    rows=data["bots"]
    if not isinstance(rows,list) or len(rows)!=3:raise ValueError("Unexpected bot records")
    def count(n):return type(n) is int and n>=0
    for i,row in zip(INSTANCES,rows):
        if set(row)!={"instance","state","servers"} or type(row["instance"]) is not int or row["instance"]!=i:raise ValueError("Unexpected bot fields")
        state=row["state"]
        if state not in ("online","offline","starting","unknown"):raise ValueError("Unexpected state")
        if state=="online":
            if not count(row["servers"]):raise ValueError("Invalid server count")
        elif row["servers"] is not None:raise ValueError("Unexpected server count")
    total=data["unique_servers"]
    if total is not None:
        if any(r["state"]!="online" for r in rows) or not count(total):raise ValueError("Invalid unique server count")
        counts=[r["servers"] for r in rows]
        if not max(counts)<=total<=sum(counts):raise ValueError("Inconsistent unique server count")
    return data

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def publish(data,token,opener=None):
    validate(data)
    opener=opener or urllib.request.build_opener(NoRedirect())
    headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"Server-DJ-Public-Status/1"}
    def call(method,url,payload=None):
        req=urllib.request.Request(url,headers=headers,method=method,data=None if payload is None else json.dumps(payload).encode())
        if payload is not None:req.add_header("Content-Type","application/json")
        with opener.open(req,timeout=20) as f:
            return json.load(f)
    current=call("GET",REPO_URL+"?ref=main")
    if current.get("path")!="status.json" or current.get("encoding")!="base64":raise ValueError("Unexpected target file")
    validate(json.loads(base64.b64decode(current["content"])))
    content=base64.b64encode((json.dumps(data,separators=(",",":"))+"\n").encode()).decode()
    call("PUT",REPO_URL,{"message":"Update public fleet status","content":content,"sha":current["sha"],"branch":"main"})

def main():
    p=argparse.ArgumentParser();p.add_argument("--publish",action="store_true");args=p.parse_args()
    cfg=json.loads((ROOT/"data/server_dj_control.json").read_text())
    if int(cfg.get("port",0))!=48763 or not cfg.get("token"):raise ValueError("Unexpected control configuration")
    data=validate(collect(lambda port:ask(port,cfg["token"])))
    if args.publish:
        if TOKEN_PATH.is_symlink() or TOKEN_PATH.stat().st_mode&0o077:raise ValueError("Token file must be private")
        token=TOKEN_PATH.read_text().strip()
        if not token:raise ValueError("Empty GitHub token file")
        publish(data,token)
        print("[PASS] Aggregate status.json published to website repository")
    print(json.dumps(data,indent=2))

if __name__=="__main__":
    try:main()
    except urllib.error.HTTPError as e:print("Status update stopped: GitHub HTTP",e.code,file=sys.stderr);sys.exit(1)
    except Exception as e:print("Status update stopped:",type(e).__name__,file=sys.stderr);sys.exit(1)
