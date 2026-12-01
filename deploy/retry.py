"""Resume the user-requested deployment using its already supplied Google inputs.

Read only the two named non-secret setup fields from the selected GitHub run.
Never print logs, credentials, recovered configuration, or signed log URLs.
"""
import json
import os
import re
import urllib.request
import urllib.parse
from finish import finish, domain

REPOSITORY = 'd-falck/entry'
SOURCE_RUN = 46552778681


class SafeLogRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,message,headers,new_url):
        redirected=super().redirect_request(request,fp,code,message,headers,new_url)
        if urllib.parse.urlparse(new_url).netloc != urllib.parse.urlparse(request.full_url).netloc:
            redirected.remove_header('Authorization')
        return redirected


def github(path):
    request = urllib.request.Request('https://api.github.com/repos/'+REPOSITORY+path,
        headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],
                 'Accept':'application/vnd.github+json','User-Agent':'Entry deployment'})
    with urllib.request.build_opener(SafeLogRedirect()).open(request,timeout=30) as response:
        return response.read()


def recover_inputs(log):
    config = {}
    for name in ['ENTRY_GOOGLE_EMAIL','GOOGLE_CLIENT_ID']:
        values = set(value.strip() for value in re.findall(r'(?m)^.*\s'+name+r': ([^\r\n]+)$',log))
        values.discard('***')
        if len(values) != 1:
            raise RuntimeError('Could not recover unambiguous Google setup from the selected deployment run')
        config[name] = values.pop()
    if '@' not in config['ENTRY_GOOGLE_EMAIL'] or not config['GOOGLE_CLIENT_ID'].endswith('.apps.googleusercontent.com'):
        raise RuntimeError('The previous run did not contain valid Google setup')
    return config


def main():
    jobs = json.loads(github(f'/actions/runs/{SOURCE_RUN}/jobs'))['jobs']
    job = next(job for job in jobs if job['name']=='deploy')
    log = github(f"/actions/jobs/{job['id']}/logs").decode('utf-8-sig')
    os.environ.update(recover_inputs(log))
    del log
    print('Reusing Google setup from the selected manual deployment. Values withheld.',flush=True)
    finish()
    domain()


if __name__ == '__main__': main()
