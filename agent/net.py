"""The only way out for the agent: it can READ the offer feed and READ the chain.

Any other host, any other chain method and any posting to the feed is refused here,
so no worker can wander off or move money.
"""
import json
import urllib.parse
import urllib.request

READ = {"eth_call", "eth_getCode", "eth_blockNumber", "eth_getTransactionCount", "eth_getBalance",
        "eth_getTransactionReceipt"}


class Refused(Exception):
    pass


class Net:
    def __init__(self, feed, rpc, timeout=10):
        self.feed_url, self.rpc_url, self.timeout = feed.rstrip("/"), rpc, timeout
        self.host = urllib.parse.urlsplit(feed).hostname

    def _open(self, url, body=None):
        req = urllib.request.Request(url, data=body, headers={
            "User-Agent": "Mozilla/5.0", "Accept": "application/json", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read(4 << 20).decode("utf-8", "ignore"))

    def feed(self, path):
        url = self.feed_url + path
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.hostname != self.host:
            raise Refused("host not allowed")
        return self._open(url)

    def rpc(self, method, params):
        if method not in READ:
            raise Refused("chain method not allowed: %s" % method)
        d = self._open(self.rpc_url, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode())
        if "error" in d:
            e = d["error"]
            raise RuntimeError(str(e.get("data") or e.get("message") or e))
        return d.get("result")

    def call(self, to, data):
        return self.rpc("eth_call", [{"to": to, "data": data}, "latest"])
