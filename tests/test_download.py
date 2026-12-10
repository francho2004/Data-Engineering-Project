import hashlib

import pytest

from extract.download import DownloadError, download
from tests.fakes import FakeResponse, FakeSession

URL = "https://example.test/file.json.gz"


def test_download_writes_file_and_checksum(tmp_path):
    body = b"abcdefghij"
    session = FakeSession([FakeResponse(200, chunks=[body[:4], body[4:]])])
    dest = tmp_path / "file.json.gz"

    info = download(session, URL, dest, expected_size=len(body), timeout=5, sleep=lambda s: None)

    assert dest.read_bytes() == body
    assert not (tmp_path / "file.json.gz.part").exists()
    assert info["bytes"] == 10
    assert info["sha256"] == hashlib.sha256(body).hexdigest()


def test_download_resumes_with_range_after_connection_reset(tmp_path):
    session = FakeSession([
        FakeResponse(200, chunks=[b"abcd", b"efgh"], fail_after=1),   # dies after 4 bytes
        FakeResponse(206, chunks=[b"efghij"]),
    ])
    dest = tmp_path / "f.gz"

    download(session, URL, dest, expected_size=10, timeout=5, sleep=lambda s: None)

    assert dest.read_bytes() == b"abcdefghij"
    assert session.calls[1][2]["headers"] == {"Range": "bytes=4-"}


def test_download_restarts_when_server_ignores_range(tmp_path):
    (tmp_path / "f.gz.part").write_bytes(b"abcd")
    session = FakeSession([FakeResponse(200, chunks=[b"abcdefghij"])])
    dest = tmp_path / "f.gz"

    download(session, URL, dest, expected_size=10, timeout=5, sleep=lambda s: None)

    assert dest.read_bytes() == b"abcdefghij"


def test_download_fails_on_size_mismatch(tmp_path):
    session = FakeSession([FakeResponse(200, chunks=[b"abc"]) for _ in range(3)])
    with pytest.raises(DownloadError):
        download(session, URL, tmp_path / "f.gz", expected_size=10, timeout=5,
                 max_retries=3, sleep=lambda s: None)
    assert not (tmp_path / "f.gz").exists()
