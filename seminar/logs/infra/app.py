import subprocess
from pathlib import Path

import aws_cdk as cdk

from stack import SeminarNamLogs

if not Path("build/layer/python").exists():
    subprocess.run(["uv", "pip", "install", "-q", "--target", "build/layer/python", "opentelemetry-api"], check=True)

app = cdk.App()
SeminarNamLogs(app, "SeminarNamLogs", env=cdk.Environment(region="us-east-1"))
app.synth()
