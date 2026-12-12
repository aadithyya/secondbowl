import json, logging
class JsonFormatter(logging.Formatter):
    def format(self, r):
        d = {"t": self.formatTime(r), "level": r.levelname, "logger": r.name, "msg": r.getMessage()}
        d.update({k: v for k, v in r.__dict__.items() if k.startswith("x_")})
        if r.exc_info: d["exc"] = self.formatException(r.exc_info)
        return json.dumps(d, default=str)
