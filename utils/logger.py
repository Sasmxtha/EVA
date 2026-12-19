import json,datetime
from utils.paths import DATA

def log(intent,status,approval,error=""):
    # Raw commands may contain credentials. Only retain the validated operation.
    row=dict(time=datetime.datetime.now().isoformat(),command="[redacted]",intent=intent,
             status=status,confirmation=approval,error=error)
    try:
        with (DATA/"Elara.log").open("a") as f:
            f.write(json.dumps(row)+"\n")
    except OSError:
        pass
