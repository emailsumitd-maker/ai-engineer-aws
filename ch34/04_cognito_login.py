"""Sign in to YOUR Cognito pool and save an access token. Needs AWS.

Needs the pool's app client id (CDK printed it as ClientId) and a user created by an admin.
The password is typed into your own terminal (getpass shows nothing as you type). It is sent
only to Cognito and is never written to disk or printed. The saved token lasts 30 minutes.
"""
import getpass
import os
import sys
from pathlib import Path

import boto3

client_id = os.environ.get("COGNITO_CLIENT_ID") or sys.exit("set COGNITO_CLIENT_ID first")
region = os.environ.get("AWS_REGION", "us-east-1")
username = input("username: ").strip()
password = getpass.getpass("password: ")

cognito = boto3.client("cognito-idp", region_name=region)       # no AWS login is needed for this
reply = cognito.initiate_auth(
    ClientId=client_id,
    AuthFlow="USER_PASSWORD_AUTH",
    AuthParameters={"USERNAME": username, "PASSWORD": password},
)
if "AuthenticationResult" not in reply:                     # e.g. NEW_PASSWORD_REQUIRED
    sys.exit(f"Cognito wants another step first: {reply.get('ChallengeName')}")
token = reply["AuthenticationResult"]["AccessToken"]
out = Path("out") / "access_token.txt"
out.parent.mkdir(exist_ok=True)
out.write_text(token, encoding="utf-8")
print(f"saved a token to {out} (valid {reply['AuthenticationResult']['ExpiresIn']} seconds)")
