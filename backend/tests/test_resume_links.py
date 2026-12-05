import pytest

from kerjaready_shared import resume_links


class FakeS3:
    def __init__(self):
        self.calls = []

    def generate_presigned_url(self, operation, Params, ExpiresIn):
        self.calls.append((operation, Params, ExpiresIn))
        return "https://example.test/signed"


@pytest.fixture
def s3(monkeypatch):
    client = FakeS3()
    monkeypatch.setattr(resume_links, "_s3", client)
    monkeypatch.setenv("RESUME_BUCKET_NAME", "kerjaready-resumes-test")
    return client


@pytest.mark.parametrize("expires_in", [300, 3600])
def test_the_link_reads_the_given_key_from_the_resume_bucket_for_the_given_time(s3, expires_in):
    assert resume_links.view_url("resumes/aaaa/331.pdf", expires_in) == "https://example.test/signed"
    assert s3.calls == [
        ("get_object", {"Bucket": "kerjaready-resumes-test", "Key": "resumes/aaaa/331.pdf"}, expires_in)
    ]


def test_the_client_uses_the_regional_endpoint_and_is_made_once(monkeypatch):
    made = []

    def client(service, **options):
        made.append((service, options))
        return FakeS3()

    monkeypatch.setattr(resume_links, "_s3", None)
    monkeypatch.setattr(resume_links.boto3, "client", client)
    monkeypatch.setenv("AWS_REGION", "ap-southeast-5")

    first = resume_links._client()
    assert resume_links._client() is first
    [(service, options)] = made
    assert service == "s3"
    assert options["region_name"] == "ap-southeast-5"
    assert options["endpoint_url"] == "https://s3.ap-southeast-5.amazonaws.com"
    assert options["config"].signature_version == "s3v4"
