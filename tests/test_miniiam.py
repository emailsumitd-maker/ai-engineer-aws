from aie.miniiam import evaluate

P = [{"Sid": "A", "Effect": "Allow", "Action": ["s3:*"], "Resource": ["*"]},
     {"Sid": "D", "Effect": "Deny", "Action": ["s3:DeleteObject"], "Resource": ["*"]}]


def test_allow_deny_and_implicit_deny():
    assert evaluate(P, "s3:GetObject", "x")[0] == "ALLOW"
    assert evaluate(P, "s3:DeleteObject", "x") == ("DENY", "explicit deny (D)")
    assert evaluate(P, "ec2:RunInstances", "x")[0] == "DENY"


def test_order_of_statements_does_not_matter():
    assert evaluate(list(reversed(P)), "s3:DeleteObject", "x")[0] == "DENY"
