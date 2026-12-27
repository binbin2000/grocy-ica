"""Supervisor entry point. No host ports or Supervisor API access required."""

import json
import os
from pathlib import Path

import uvicorn
from pydantic import BaseModel, Field, SecretStr

from .api import app


class Options(BaseModel):
    family_token: SecretStr = SecretStr("")
    demo_mode: bool = False
    store: str = "1004219"
    history_days: int = Field(default=365, ge=1, le=3660)
    imap_folder: str = "INBOX"
    imap_host: str = ""
    imap_user: str = ""
    imap_alias: str = ""
    imap_password: SecretStr = SecretStr("")
    imap_sender: str = ""
    grocy_url: str = ""
    grocy_key: SecretStr = SecretStr("")

    def mailbox(self) -> dict:
        if not all(
            (self.imap_host, self.imap_user, self.imap_alias, self.imap_password)
        ):
            raise ValueError
        return dict(
            IMAP_HOST=self.imap_host,
            IMAP_USER=self.imap_user,
            IMAP_ALIAS=self.imap_alias,
            IMAP_PASSWORD=self.imap_password.get_secret_value(),
        )


def main():
    os.umask(0o077)
    try:
        app.state.options = Options(
            **json.loads(Path("/data/options.json").read_text())
        )
        directory = Path("/data/history")
        directory.mkdir(exist_ok=True)
        if directory.is_symlink():
            raise ValueError
        os.chmod("/data", 0o711)
        os.chown(directory, 10001, 10001)
        os.setgroups([])
        os.setgid(10001)
        os.setuid(10001)
        os.environ["DATABASE"] = str(directory / "history.sqlite")
    except Exception:
        raise SystemExit("Kontrollera appens inställningar och datakatalog.") from None
    uvicorn.run(app, host="0.0.0.0", port=8099, proxy_headers=False, access_log=False)


if __name__ == "__main__":
    main()
