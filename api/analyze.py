"""Vercel entrypoint for particle analysis."""

from server import Handler


class handler(Handler):
    def do_POST(self):
        self.path = '/api/analyze'
        return super().do_POST()
