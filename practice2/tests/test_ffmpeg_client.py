from services import ffmpeg_client


def test_convert_with_ffmpeg_forwards_optional_height(monkeypatch):
    calls = []

    def post_video(path, video):
        calls.append((path, video))
        return b"encoded-video"

    monkeypatch.setattr(ffmpeg_client, "_post_video", post_video)

    result = ffmpeg_client.convert_with_ffmpeg(b"source-video", "vp9", 720)

    assert result == b"encoded-video"
    assert calls == [("/convert?codec=vp9&height=720", b"source-video")]
