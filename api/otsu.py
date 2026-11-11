"""Vercel entrypoint for Otsu thresholding."""

from server import Handler


class handler(Handler):
    def do_POST(self):
        self.path = '/api/otsu'
        return super().do_POST()
