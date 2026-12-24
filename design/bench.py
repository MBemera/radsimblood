import json, os, shutil, statistics, subprocess, sys, time
PORT=18931
ROOT='/tmp/opencode/perf'
HOME=f'{ROOT}/home'
def setup():
    shutil.rmtree(HOME, ignore_errors=True)
    os.makedirs(f'{HOME}/.radsim', exist_ok=True)
    json.dump({"last_provider":"openrouter","last_model":"mock-model","show_reasoning":False,"auto_confirm":True}, open(f'{HOME}/.radsim/settings.json','w'))
    open(f'{HOME}/.radsim/.env','w').write('OPENROUTER_API_KEY="sk-test-valid-1234567890"\n')
    os.makedirs(f'{ROOT}/cwd', exist_ok=True)
def run_case(binpath, args, env=None, stdin=None, n=25, cwd=None):
    ts=[]
    for _ in range(n):
        e=os.environ.copy(); e.update({'HOME':HOME,'RADSIM_BASE_URL':f'http://127.0.0.1:{PORT}/v1','RADSIM_API_KEY':'sk-test-valid-1234567890','RADSIM_QUIET':'1'})
        if env: e.update(env)
        t=time.perf_counter_ns()
        p=subprocess.run([binpath]+args, input=stdin, env=e, cwd=cwd or f'{ROOT}/cwd', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ts.append((time.perf_counter_ns()-t)/1e6)
        if p.returncode not in (0,1): print('WARN rc', p.returncode, args, file=sys.stderr)
    return statistics.median(ts), min(ts)
def main(binpath):
    setup()
    srv=subprocess.Popen([sys.executable,f'{ROOT}/mock_server.py',str(PORT),'stream'],cwd=f'{ROOT}/sample',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    time.sleep(0.4)
    try:
        cases={
          'version':(['--version'],None,None),
          'help':(['--help'],None,None),
          'slash':([],None,b'/settings\n/exit\n'),
          'e2e_stream':(['--print','--yes','--skip-onboarding','run the benchmark tools'],None,None),
          'e2e_nostream':(['--print','--yes','--no-stream','--skip-onboarding','run the benchmark tools'],None,None),
        }
        res={}
        for name,(args,env,stdin) in cases.items():
            med,mn=run_case(binpath,args,env,stdin,25)
            res[name]=med
            print(f'{name:14s} median={med:8.3f}ms min={mn:8.3f}ms')
        return res
    finally:
        srv.terminate(); srv.wait()
if __name__=='__main__':
    main(sys.argv[1])
