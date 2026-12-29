import base64,copy,datetime,json,unittest
from status_publish import collect,validate,publish,REPO_URL

def fake(port):
    if port==48763:return {"workers":[{"instance":i,"port":48763+i,"running":True} for i in (1,2,3)]}
    return {"ready":True,"guilds":[{"id":"123","name":"PRIVATE","title":"PRIVATE TRACK","requester":"PRIVATE PERSON"},{"id":str(port),"queue":["PRIVATE SONG"]}]}
class Tests(unittest.TestCase):
    def test_deduplicated_only_aggregate(self):
        data=validate(collect(fake))
        self.assertEqual(data["unique_servers"],4)
        self.assertEqual([b["servers"] for b in data["bots"]],[2,2,2])
        self.assertNotIn("PRIVATE",json.dumps(data))
        self.assertNotIn("48764",json.dumps(data))
    def test_unavailable(self):
        def f(port):raise OSError()
        data=validate(collect(f))
        self.assertTrue(all(b["state"]=="unknown" for b in data["bots"]));self.assertIsNone(data["unique_servers"])
    def test_offline(self):
        def f(port):
            d=fake(port)
            if port==48763:d["workers"][1]["running"]=False
            return d
        data=validate(collect(f));self.assertEqual(data["bots"][1]["state"],"offline");self.assertIsNone(data["unique_servers"])
    def test_wrong_port(self):
        def f(port):
            d=fake(port)
            if port==48763:d["workers"][1]["port"]=9999
            return d
        self.assertEqual(validate(collect(f))["bots"][1]["state"],"unknown")
    def test_starting(self):
        def f(port):return {"ready":False} if port==48766 else fake(port)
        self.assertEqual(validate(collect(f))["bots"][2]["state"],"starting")
    def test_extra_private_field_blocked(self):
        d=collect(fake);d["bots"][0]["guild_ids"]=["123"]
        with self.assertRaises(ValueError):validate(d)
    def test_publish_target(self):
        import io
        class Mock:
            def __init__(self):self.requests=[]
            def open(self,req,timeout):
                self.requests.append(req)
                if req.method=="GET":
                    a=collect(fake);a["updated_at"]=None
                    return io.BytesIO(json.dumps({"path":"status.json","encoding":"base64","content":base64.b64encode(json.dumps(a).encode()).decode(),"sha":"test"}).encode())
                return io.BytesIO(b'{}')
        op=Mock();d=collect(fake);publish(d,"test-token",op)
        self.assertEqual([r.full_url for r in op.requests],[REPO_URL+"?ref=main",REPO_URL])
        payload=json.loads(op.requests[1].data)
        self.assertEqual(json.loads(base64.b64decode(payload["content"])),d)
    def test_unknown_unique_rejected(self):
        d=collect(fake);d["unique_servers"]=99999
        with self.assertRaises(ValueError):validate(d)
if __name__=="__main__":unittest.main()
