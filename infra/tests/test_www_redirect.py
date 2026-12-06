import json
import subprocess

import pytest

from stacks.kerjaready_domain_stack import DOMAIN_NAME, WWW_DOMAIN_NAME

SITE_URL = f"https://{DOMAIN_NAME}"
NODE_RUNNER = """
const vm = require("node:vm");
const { code, event } = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
const context = {};
vm.runInNewContext(code, context);
process.stdout.write(JSON.stringify(context.handler(event)));
"""


def viewer_request(host, uri="/", querystring=None):
    return {
        "version": "1.0",
        "context": {"eventType": "viewer-request"},
        "viewer": {"ip": "203.0.113.10"},
        "request": {
            "method": "GET",
            "uri": uri,
            "querystring": querystring or {},
            "headers": {"host": {"value": host}},
            "cookies": {},
        },
    }


@pytest.fixture(scope="module")
def run_redirect(template):
    [function] = template.find_resources("AWS::CloudFront::Function").values()
    code = function["Properties"]["FunctionCode"]

    def run(event):
        result = subprocess.run(
            ["node", "-e", NODE_RUNNER],
            input=json.dumps({"code": code, "event": event}),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    return run


def redirect_to(location):
    return {"statusCode": 301, "statusDescription": "Moved Permanently", "headers": {"location": {"value": location}}}


def test_www_redirects_to_the_site_keeping_the_path_and_query(run_redirect):
    event = viewer_request(
        WWW_DOMAIN_NAME, "/jobs/12", {"q": {"value": "data%20analyst"}, "page": {"value": "2"}}
    )
    assert run_redirect(event) == redirect_to(f"{SITE_URL}/jobs/12?q=data%20analyst&page=2")


def test_www_keeps_every_value_of_a_repeated_query_key_in_order(run_redirect):
    querystring = {
        "tag": {"value": "a", "multiValue": [{"value": "a"}, {"value": "b"}]},
        "sort": {"value": "new"},
    }
    event = viewer_request(WWW_DOMAIN_NAME, "/jobs", querystring)
    assert run_redirect(event) == redirect_to(f"{SITE_URL}/jobs?tag=a&tag=b&sort=new")


def test_www_without_a_query_redirects_to_the_same_path_with_no_question_mark(run_redirect):
    assert run_redirect(viewer_request(WWW_DOMAIN_NAME)) == redirect_to(f"{SITE_URL}/")


def test_the_www_host_is_matched_whatever_its_case(run_redirect):
    assert run_redirect(viewer_request("WWW.KerjaReady.ME", "/sign-in")) == redirect_to(f"{SITE_URL}/sign-in")


@pytest.mark.parametrize("host", [DOMAIN_NAME, "d111111abcdef8.cloudfront.net"])
def test_the_site_and_the_cloudfront_url_are_served_without_a_redirect(run_redirect, host):
    event = viewer_request(host, "/jobs/12", {"q": {"value": "data"}})
    assert run_redirect(event) == event["request"]
