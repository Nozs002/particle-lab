"""Vercel entrypoint for the health check."""

from server import Handler


class handler(Handler):
    def do_GET(self):
        self.path = '/api/health'
        return super().do_GET()
