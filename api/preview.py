"""Vercel entrypoint for image previews."""

from server import Handler


class handler(Handler):
    def do_POST(self):
        self.path = '/api/preview'
        return super().do_POST()
