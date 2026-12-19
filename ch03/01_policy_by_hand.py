"""Read a policy the way IAM does: which requests pass? Offline model, not AWS."""
from aie.miniiam import evaluate

policy = [
    {"Sid": "CallModels", "Effect": "Allow",
     "Action": ["bedrock:InvokeModel*", "bedrock:Converse*"], "Resource": ["*"]},
    {"Sid": "ReadLabBucket", "Effect": "Allow", "Action": ["s3:GetObject", "s3:ListBucket"],
     "Resource": ["arn:aws:s3:::aie-lab-data", "arn:aws:s3:::aie-lab-data/*"]},
    {"Sid": "NeverTouchBilling", "Effect": "Deny", "Action": ["aws-portal:*", "billing:*"],
     "Resource": ["*"]},
]
requests = [
    ("bedrock:Converse", "*"),
    ("bedrock:InvokeModelWithResponseStream", "*"),
    ("s3:GetObject", "arn:aws:s3:::aie-lab-data/kev.json"),
    ("s3:PutObject", "arn:aws:s3:::aie-lab-data/kev.json"),
    ("s3:GetObject", "arn:aws:s3:::other-bucket/x"),
    ("billing:ViewBilling", "*"),
]
for action, resource in requests:
    decision, why = evaluate(policy, action, resource)
    shown = resource.replace("arn:aws:s3:::", "s3:")
    print(f"{decision:<5} {action:<38} {shown:<26} {why}")
