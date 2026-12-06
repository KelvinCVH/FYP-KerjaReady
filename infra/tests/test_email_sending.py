from collections import Counter

import pytest

SENDER = "kerjaready-send-decision-email"
DECIDER = "kerjaready-decide-application"
FROM_NOREPLY = {"StringEquals": {"ses:FromAddress": "noreply@kerjaready.me"}}
CONFIGURATION_SET_NAME = "kerjaready-email"


def only(template, resource_type):
    [(logical_id, resource)] = template.find_resources(resource_type).items()
    return logical_id, resource


def function_ids(template):
    return {
        resource["Properties"].get("FunctionName"): logical_id
        for logical_id, resource in template.find_resources("AWS::Lambda::Function").items()
    }


def function(template, name):
    return template.find_resources("AWS::Lambda::Function")[function_ids(template)[name]]


def role_statements(template, name):
    return statements_of(template, function_ids(template)[name])


def statements_of(template, function_id):
    resource = template.find_resources("AWS::Lambda::Function")[function_id]
    role_id = resource["Properties"]["Role"]["Fn::GetAtt"][0]
    return [
        statement
        for policy in template.find_resources("AWS::IAM::Policy").values()
        if {"Ref": role_id} in policy["Properties"]["Roles"]
        for statement in policy["Properties"]["PolicyDocument"]["Statement"]
    ]


def actions(statement):
    return statement["Action"] if isinstance(statement["Action"], list) else [statement["Action"]]


def resources(statement):
    return statement["Resource"] if isinstance(statement["Resource"], list) else [statement["Resource"]]


def queue_id(template, name):
    [logical_id] = [
        logical_id
        for logical_id, queue in template.find_resources("AWS::SQS::Queue").items()
        if queue["Properties"]["QueueName"] == name
    ]
    return logical_id


def arn(template, service_resource):
    return {"Fn::Join": ["", ["arn:", {"Ref": "AWS::Partition"}, f":ses:ap-southeast-5:123456789012:{service_resource}"]]}


def test_kerjaready_me_is_an_ses_identity_with_2048_bit_easy_dkim_and_the_configuration_set(template):
    _, identity = only(template, "AWS::SES::EmailIdentity")
    configuration_set_id, _ = only(template, "AWS::SES::ConfigurationSet")
    assert identity["Properties"] == {
        "EmailIdentity": "kerjaready.me",
        "DkimSigningAttributes": {"NextSigningKeyLength": "RSA_2048_BIT"},
        "ConfigurationSetAttributes": {"ConfigurationSetName": {"Ref": configuration_set_id}},
    }


def test_the_configuration_set_suppresses_bounces_and_complaints_and_tracks_nothing(template):
    _, configuration_set = only(template, "AWS::SES::ConfigurationSet")
    assert configuration_set["Properties"] == {
        "Name": CONFIGURATION_SET_NAME,
        "SuppressionOptions": {"SuppressedReasons": ["BOUNCE", "COMPLAINT"]},
    }
    assert template.find_resources("AWS::SES::ConfigurationSetEventDestination") == {}


@pytest.mark.parametrize("token", [1, 2, 3])
def test_each_dkim_record_is_a_cname_in_the_kerjaready_me_zone(template, token):
    identity_id, _ = only(template, "AWS::SES::EmailIdentity")
    [record] = [
        record
        for record in template.find_resources("AWS::Route53::RecordSet", {"Properties": {"Type": "CNAME"}}).values()
        if record["Properties"]["Name"] == {"Fn::GetAtt": [identity_id, f"DkimDNSTokenName{token}"]}
    ]
    assert record["Properties"]["ResourceRecords"] == [{"Fn::GetAtt": [identity_id, f"DkimDNSTokenValue{token}"]}]
    assert record["Properties"]["HostedZoneId"] == site_zone(template)


def site_zone(template):
    [record] = template.find_resources(
        "AWS::Route53::RecordSet", {"Properties": {"Name": "kerjaready.me.", "Type": "A"}}
    ).values()
    return record["Properties"]["HostedZoneId"]


def test_the_dmarc_record_is_a_none_policy_in_the_same_zone(template):
    [record] = template.find_resources("AWS::Route53::RecordSet", {"Properties": {"Type": "TXT"}}).values()
    assert record["Properties"]["Name"] == "_dmarc.kerjaready.me."
    assert record["Properties"]["ResourceRecords"] == ['"v=DMARC1; p=none;"']
    assert record["Properties"]["HostedZoneId"] == site_zone(template)


def test_the_zone_holds_the_site_aliases_the_dkim_records_and_dmarc(template):
    records = template.find_resources("AWS::Route53::RecordSet").values()
    assert Counter(record["Properties"]["Type"] for record in records) == {"A": 2, "AAAA": 2, "CNAME": 3, "TXT": 1}


def test_failed_emails_are_retried_three_times_then_kept_for_14_days(template):
    queue = template.find_resources("AWS::SQS::Queue")[queue_id(template, "kerjaready-decision-email")]
    dead_letter_id = queue_id(template, "kerjaready-decision-email-dlq")
    dead_letter = template.find_resources("AWS::SQS::Queue")[dead_letter_id]

    assert queue["Properties"]["RedrivePolicy"] == {
        "deadLetterTargetArn": {"Fn::GetAtt": [dead_letter_id, "Arn"]},
        "maxReceiveCount": 3,
    }
    assert dead_letter["Properties"]["MessageRetentionPeriod"] == 14 * 24 * 60 * 60
    for item in (queue, dead_letter):
        assert item["Properties"]["SqsManagedSseEnabled"] is True


def test_the_queue_hides_a_message_longer_than_the_sender_can_run(template):
    queue = template.find_resources("AWS::SQS::Queue")[queue_id(template, "kerjaready-decision-email")]
    sender = function(template, SENDER)["Properties"]
    assert sender["Timeout"] == 60
    assert queue["Properties"]["VisibilityTimeout"] == 360 > sender["Timeout"]


@pytest.mark.parametrize("name", ["kerjaready-decision-email", "kerjaready-decision-email-dlq"])
def test_both_queues_refuse_requests_without_tls(template, name):
    logical_id = queue_id(template, name)
    [policy] = [
        policy
        for policy in template.find_resources("AWS::SQS::QueuePolicy").values()
        if policy["Properties"]["Queues"] == [{"Ref": logical_id}]
    ]
    [statement] = policy["Properties"]["PolicyDocument"]["Statement"]
    assert statement["Effect"] == "Deny"
    assert statement["Condition"] == {"Bool": {"aws:SecureTransport": "false"}}


def test_the_sender_reads_the_queue_and_reports_failures_per_message(template):
    [mapping] = template.find_resources("AWS::Lambda::EventSourceMapping").values()
    assert mapping["Properties"] == {
        "BatchSize": 10,
        "EventSourceArn": {"Fn::GetAtt": [queue_id(template, "kerjaready-decision-email"), "Arn"]},
        "FunctionName": {"Ref": function_ids(template)[SENDER]},
        "FunctionResponseTypes": ["ReportBatchItemFailures"],
        "ScalingConfig": {"MaximumConcurrency": 2},
    }


def test_the_sender_uses_the_shared_layer_the_data_api_and_the_site_url(template):
    sender = function(template, SENDER)["Properties"]
    configuration_set_id, _ = only(template, "AWS::SES::ConfigurationSet")
    variables = sender["Environment"]["Variables"]

    assert sender["Runtime"] == "python3.12" and sender["Handler"] == "send_decision_email.handler"
    assert any(layer["Ref"].startswith("SharedCodeLayer") for layer in sender["Layers"])
    assert set(variables) == {
        "CLUSTER_ARN", "SECRET_ARN", "DATABASE_NAME", "SITE_URL", "EMAIL_FROM", "EMAIL_CONFIGURATION_SET",
    }
    assert variables["SITE_URL"] == "https://kerjaready.me"
    assert variables["EMAIL_FROM"] == "KerjaReady <noreply@kerjaready.me>"
    assert variables["EMAIL_CONFIGURATION_SET"] == {"Ref": configuration_set_id}
    assert any("rds-data:ExecuteStatement" in actions(statement) for statement in role_statements(template, SENDER))


def test_the_sender_sends_only_as_noreply_through_the_identity_and_the_configuration_set(template):
    identity_id, _ = only(template, "AWS::SES::EmailIdentity")
    ses_statements = [
        statement for statement in role_statements(template, SENDER)
        if any(action.startswith("ses:") for action in actions(statement))
    ]
    identity_arn = {"Fn::Join": ["", [
        "arn:", {"Ref": "AWS::Partition"}, ":ses:ap-southeast-5:123456789012:identity/", {"Ref": identity_id},
    ]]}

    assert {"Effect": "Allow", "Action": "ses:SendEmail", "Condition": FROM_NOREPLY,
            "Resource": [identity_arn, arn(template, f"configuration-set/{CONFIGURATION_SET_NAME}")]} in ses_statements


def test_while_ses_is_in_the_sandbox_the_sender_may_name_verified_recipients_but_only_as_noreply(template):
    ses_statements = [
        statement for statement in role_statements(template, SENDER)
        if any(action.startswith("ses:") for action in actions(statement))
    ]
    assert {"Effect": "Allow", "Action": "ses:SendEmail", "Condition": FROM_NOREPLY,
            "Resource": arn(template, "identity/*")} in ses_statements
    assert len(ses_statements) == 2


def test_every_ses_permission_is_send_email_from_noreply_only(template):
    sender_id = function_ids(template)[SENDER]
    for function_id in template.find_resources("AWS::Lambda::Function"):
        for statement in statements_of(template, function_id):
            ses_actions = [action for action in actions(statement) if action.startswith("ses:")]
            if not ses_actions:
                continue
            assert function_id == sender_id
            assert ses_actions == ["ses:SendEmail"] and statement["Condition"] == FROM_NOREPLY
            assert "*" not in resources(statement)


def test_the_decision_function_can_only_send_messages_to_the_queue(template):
    queue_arn = {"Fn::GetAtt": [queue_id(template, "kerjaready-decision-email"), "Arn"]}
    decider = function(template, DECIDER)["Properties"]
    sqs_statements = [
        statement for statement in role_statements(template, DECIDER)
        if any(action.startswith("sqs:") for action in actions(statement))
    ]

    assert sqs_statements == [{"Action": "sqs:SendMessage", "Effect": "Allow", "Resource": queue_arn}]
    assert decider["Environment"]["Variables"]["DECISION_EMAIL_QUEUE_URL"] == {
        "Ref": queue_id(template, "kerjaready-decision-email")
    }


def test_only_the_decision_function_sends_to_the_queue_and_only_the_sender_reads_it(template):
    queue_ids = {queue_id(template, "kerjaready-decision-email"), queue_id(template, "kerjaready-decision-email-dlq")}
    ids = function_ids(template)
    for function_id in template.find_resources("AWS::Lambda::Function"):
        for statement in statements_of(template, function_id):
            sqs_actions = [action for action in actions(statement) if action.startswith("sqs:")]
            if not sqs_actions:
                continue
            assert {item["Fn::GetAtt"][0] for item in resources(statement)} <= queue_ids
            if "sqs:SendMessage" in sqs_actions:
                assert function_id == ids[DECIDER]
            if "sqs:ReceiveMessage" in sqs_actions:
                assert function_id == ids[SENDER]
