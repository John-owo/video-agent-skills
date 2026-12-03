"""Tiny client for `concat.exe --mcp headless` (JSON-RPC over stdio).

    from cc import Concat
    c = Concat()                                   # writes allowed under D:\\video-agent only
    c('project_create', location=..., name=..., video={...})
    tools = c.tools()                              # live tool list + input schemas
    c.export(project_path, out_mp4, crf=18, codec='h264')
    c.close()

Tool errors raise RuntimeError with Concat's own message. Override the write root with the
CONCAT_MCP_ROOTS environment variable or Concat(roots=...).
"""
import json, os, subprocess

EXE = os.path.expandvars(r'%LOCALAPPDATA%\Programs\Concat\concat.exe')


class Concat:
    def __init__(self, roots=None):
        roots = roots or os.environ.get('CONCAT_MCP_ROOTS') or r'D:\video-agent'
        env = dict(os.environ, CONCAT_MCP_ROOTS=roots)
        self.p = subprocess.Popen([EXE, '--mcp', 'headless'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, env=env, text=True, encoding='utf-8')
        self.nid = 0
        self.rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {},
                                'clientInfo': {'name': 'cc', 'version': '1'}})
        self.rpc('notifications/initialized', notify=True)

    def rpc(self, method, params=None, notify=False):
        m = {'jsonrpc': '2.0', 'method': method}
        if params is not None: m['params'] = params
        if not notify: self.nid += 1; m['id'] = self.nid
        self.p.stdin.write(json.dumps(m) + '\n'); self.p.stdin.flush()
        if notify: return None
        while True:
            line = self.p.stdout.readline()
            if not line: raise RuntimeError('concat.exe closed the pipe')
            r = json.loads(line)
            if r.get('id') == self.nid: return r

    def tools(self):
        return self.rpc('tools/list').get('result', {}).get('tools', [])

    def __call__(self, _tool, **a):
        r = self.rpc('tools/call', {'name': _tool, 'arguments': a})
        res = r.get('result', {})
        txt = ''.join(c.get('text', '') for c in res.get('content', []))
        if res.get('isError') or 'error' in r:
            raise RuntimeError(f'{_tool} -> {txt or r}')
        try: return json.loads(txt)
        except Exception: return txt

    def export(self, path, out, **kw):
        j = self('export_start', path=path, output=out, **kw)
        j = j.get('job') if isinstance(j, dict) else j
        while True:
            st = self('export_wait', job=j, timeoutSeconds=600)
            if st.get('state') != 'running': return st

    def close(self):
        self.p.stdin.close(); self.p.wait(timeout=60)


if __name__ == '__main__':   # py cc.py [tool-name] -> list tools, or print one tool's input schema
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    c = Concat()
    for t in c.tools():
        if len(sys.argv) > 1:
            if t['name'] == sys.argv[1]: print(json.dumps(t, ensure_ascii=False, indent=1))
        else:
            print(t['name'], '-', (t.get('description') or '').split('\n')[0][:110])
    c.close()
