"""CDK app for the mini-project: all stacks, deployed with `cdk deploy --all`, cleaned up with `cdk destroy --all`.

    cdk synth                  # N = 5, Stage 1/2 provisioned 25 WCU / 25 RCU
    cdk deploy --all -c n=10 -c wcu=50 -c rcu=50
"""

import os

from aws_cdk import App, Environment, Tags

from api import ApiStack
from auth import AuthStack
from dashboard import DashboardStack
from lab import LabStack
from stages import BufferedStack, NaiveOrAtomicStack
from web import WebFilesStack, WebStack

app = App()
ctx = app.node.try_get_context
env = Environment(account=os.environ.get("CDK_DEFAULT_ACCOUNT"), region="us-east-1")
wcu, rcu = int(ctx("wcu") or 25), int(ctx("rcu") or 25)

# Order: Web -> Auth (callback uses CloudFront domain, test key) -> Stage 1/2/3 -> Lab -> Api -> WebFiles (config.js), Dashboard
web = WebStack(app, "ProjectWeb", env=env)
auth = AuthStack(app, "ProjectAuth", web_url=web.url, env=env)
key = auth.test_key
stage1 = NaiveOrAtomicStack(app, "ProjectStage1", stage="stage1", wcu=wcu, rcu=rcu, test_key=key, env=env)
stage2 = NaiveOrAtomicStack(app, "ProjectStage2", stage="stage2", wcu=wcu, rcu=rcu, test_key=key, env=env)
stage3 = BufferedStack(app, "ProjectStage3", n=int(ctx("n") or 5), test_key=key, env=env)
lab = LabStack(app, "ProjectLab", stages={"stage1": stage1, "stage2": stage2, "stage3": stage3}, test_key=key, env=env)
functions = {**stage1.functions, **stage2.functions, **stage3.functions, **lab.functions}
api = ApiStack(app, "ProjectApi", functions=functions, web_url=web.url, auth=auth, env=env)
WebFilesStack(app, "ProjectWebFiles", web=web, api_url=api.api.url, auth=auth, env=env)
DashboardStack(app, "ProjectDashboard", stages=[stage1, stage2, stage3], functions=functions, api=api.api, env=env)

Tags.of(app).add("Project", "cloud-261-project")
app.synth()
