# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28"]
# ///
"""Start the whole platform on this computer, with one assessment ready to show.

    uv run demo.py            start, and load the sample assessment
    uv run demo.py --check    the same, then fail unless every step gave a result
    uv run demo.py --live     use a real model, with OPENAI_API_KEY from your environment
    uv run demo.py --stop     stop, and keep the data
    uv run demo.py --reset    stop, and delete the data

It needs Docker and uv. It reads no .env file.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).parent
SAMPLES = ROOT / "docs" / "samples"
TITLE = "Online Checkout and Refunds"
PORT = os.environ.get("RCA_PORT", "3000")
URL = f"http://localhost:{PORT}"
# These accounts exist only in the demo. auth-service/src/seed.ts creates them.
ANALYST = {"email": "analyst@example.com", "password": "Analyst1234!"}

# Which control in the sample library answers which sample risk.
CONTROLS = {
    "R001E": ("Device fingerprinting", "3-D Secure", "Address and velocity"),
    "R002E": ("Login rate limiting", "Multi-factor"),
    "R003E": ("Promotion eligibility", "Referral reward"),
    "R004E": ("Return authorization", "Chargeback monitoring"),
    "R005E": ("Seller identity",),
    "R006I": ("Refund approval", "Customer data access"),
    "R007E": ("Gift card velocity",),
    "R008E": ("Delivery evidence",),
    "R009E": ("Price-mismatch",),
    "R010I": ("Segregation of duties", "Quarterly access"),
}


def compose(*args: str, env: dict | None = None) -> None:
    command = ["docker", "compose", "-f", str(ROOT / "docker-compose.demo.yml"), *args]
    if subprocess.run(command, check=False, env={**os.environ, **(env or {})}).returncode:
        sys.exit(f"Docker could not finish: docker compose {' '.join(args)}")


def model_settings(live: bool) -> dict:
    if not live:
        return {"RCA_DEMO_MODE": "true"}
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        sys.exit("--live needs OPENAI_API_KEY in your environment. Each assessment costs money.")
    return {
        "RCA_DEMO_MODE": "false",
        "RCA_MODEL_KEY": key,
        "RCA_MODEL_URL": os.environ.get("OPENAI_API_URL", "https://api.openai.com/v1"),
        "RCA_MODEL_NAME": os.environ.get("OPENAI_MODEL", "gpt-4o"),
    }


class Platform:
    """Does what an analyst does in the pages, through the same addresses."""

    def __init__(self) -> None:
        # A real model can take minutes for one step.
        self.http = httpx.Client(base_url=URL, headers={"Origin": URL}, timeout=300)

    def call(self, method: str, path: str, **kwargs):
        reply = self.http.request(method, f"/api{path}", **kwargs)
        if reply.is_error:
            sys.exit(f"{method} {path} failed with {reply.status_code}: {reply.text[:300]}")
        return reply.json() if reply.content else None

    def sign_in(self) -> None:
        for _ in range(60):  # the accounts are created while the pages start
            try:
                if self.http.post("/api/auth/sign-in/email", json=ANALYST).is_success:
                    return
            except httpx.TransportError:
                pass
            time.sleep(1)
        sys.exit("The sample account can't sign in. See: docker compose -p rca-demo logs")

    def find(self) -> str | None:
        found = self.call("GET", "/v1/assessments")
        return next(
            (a["id"] for a in found if a["title"] == TITLE and a["status"] == "complete"), None
        )

    def load(self, pack: str = "ecommerce") -> str:
        folder = SAMPLES / pack

        def file(name: str) -> dict:
            kind = "wordprocessingml.document" if name.endswith("docx") else "spreadsheetml.sheet"
            mime = f"application/vnd.openxmlformats-officedocument.{kind}"
            return {"file": (name, (folder / name).read_bytes(), mime)}

        say("Uploading the control library and the risk taxonomy")
        self.call("POST", "/v1/controls/upload", files=file("controls.xlsx"))
        if not any(t["file_name"] for t in self.call("GET", "/v1/taxonomy")):
            new = self.call("POST", "/v1/taxonomy", json={"name": "E-commerce sample"})
            self.call("POST", f"/v1/taxonomy/{new['id']}/upload", files=file("taxonomy.xlsx"))

        unit = self.call("POST", "/v1/assessments", json={"title": TITLE})["id"]
        path = f"/v1/assessments/{unit}"
        details = {
            "business_unit": "Commerce",
            "unit_id": "UNIT-004",
            "owner": "Head of Commerce Operations",
            "assessment_date": time.strftime("%Y-%m-%d"),
            "taxonomy_scope": "both",
        }
        self.call("PATCH", path, json=details)
        self.call("POST", f"/v1/upload?assessment_id={unit}", files=file("business_process.docx"))

        say("Step 1: reading the business process")
        self.call("POST", f"{path}/ao-overview", json={})
        say("Step 2: answering the questionnaire")
        answers = self.call("POST", f"{path}/qa-run")
        saved = {name: answers[name] for name in ("answers", "rationale")}
        self.call("PATCH", path, json={"questionnaire": {"qa": saved}})
        say("Step 3: finding the risks that apply")
        self.call("POST", f"{path}/risks/import-from-taxonomy")
        self.agent("risk-applicability", unit)
        say("Step 4: rating the risks before controls")
        self.agent("inherent-risk-ratings", unit)
        say("Step 5: linking and rating controls")
        self.link_controls(path)
        self.agent("controls-effectiveness", unit)
        say("Step 6: working out what risk is left")
        self.agent("residual-risk-ratings", unit)
        self.finish(path)
        return unit

    def agent(self, step: str, unit: str) -> None:
        self.call("POST", f"/v1/agent/{step}", json={"assessment_id": unit})

    def link_controls(self, path: str) -> None:
        library = self.call("GET", "/v1/controls?page_size=500")["items"]
        for risk in self.call("GET", f"{path}/risks"):
            for start in CONTROLS.get(risk["taxonomy_risk_id"], ()):
                item = next(c for c in library if c["name"].startswith(start))
                body = {
                    "risk_id": risk["id"],
                    "name": item["name"],
                    "type": item["control_type"],
                    "is_key": item["is_key_control"],
                    "description": item["description"],
                }
                self.call("POST", f"{path}/controls", json=body)

    def finish(self, path: str) -> None:
        """Save the highest rating of each kind on the dashboard, as the last page does."""
        levels = ["Low", "Medium", "High", "Very High"]
        risks = [r for r in self.call("GET", f"{path}/risks") if r["applicable"]]
        controls = self.call("GET", f"{path}/controls")
        weakest = min(
            (c["overall_effectiveness"] for c in controls),
            key=["Ineffective", "Moderately Effective", "Effective"].index,
        )
        body = {
            "inherent_risk_rating": max((r["inherent_impact"] for r in risks), key=levels.index),
            "residual_risk_rating": max((r["residual_impact"] for r in risks), key=levels.index),
            "controls_effectiveness_rating": weakest,
            "assessment_end_date": time.strftime("%Y-%m-%d"),
            "status": "complete",
            "current_step": 7,
        }
        self.call("PATCH", path, json=body)

    def check(self, unit: str) -> None:
        """Fail unless every step left a result that a person could review."""
        path = f"/v1/assessments/{unit}"
        answers = self.call("GET", f"{path}/qa-answers")
        risks = self.call("GET", f"{path}/risks")
        controls = self.call("GET", f"{path}/controls")
        document = self.call("GET", f"{path}/documents")[0]
        stored = self.http.get(f"/api{path}/documents/{document['id']}/file").content
        used = [r for r in risks if r["applicable"]]
        summary = self.call("GET", f"{path}/summary")
        report = self.http.get(f"/api{path}/report.pdf").content
        checks = {
            "the questionnaire has answers of both kinds": {"yes", "no"}
            == set(answers["answers"].values()),
            "every risk has a decision and a statement": len(risks) == 10
            and all(r["applicable"] is not None and r["rationale"] for r in risks),
            "insider risks are marked as such": {r["source"] for r in risks} == {"EXT", "INT"},
            "every risk that applies has both ratings": bool(used)
            and all(r["inherent_impact"] and r["residual_impact"] for r in used),
            "controls lower the risk somewhere": any(
                r["inherent_impact"] != r["residual_impact"] for r in used
            ),
            "every control has a rating": bool(controls)
            and all(c["overall_effectiveness"] for c in controls),
            "the uploaded file can be downloaded": stored
            == (SAMPLES / "ecommerce" / "business_process.docx").read_bytes(),
            "the summary has mixed ratings": len(summary["residual"]["spread"]) >= 3,
            "the report is a PDF": report.startswith(b"%PDF"),
            "nobody can sign up": self.http.post(
                "/api/auth/sign-up/email",
                json={"email": "new@example.com", "password": "New12345!", "name": "New"},
            ).is_error,
        }
        for name, passed in checks.items():
            print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
        if not all(checks.values()):
            sys.exit(1)
        for risk in used:
            print(f"  {risk['name']}: {risk['inherent_impact']} -> {risk['residual_impact']}")


def say(text: str) -> None:
    print(f"  {text}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    choice = parser.add_mutually_exclusive_group()
    for name in ("check", "live", "stop", "reset"):
        choice.add_argument(f"--{name}", action="store_true")
    args = parser.parse_args()

    if not shutil.which("docker"):
        sys.exit("Docker is not installed. See https://docs.docker.com/get-started/get-docker/")
    if args.stop or args.reset:
        compose("down", *(["--volumes"] if args.reset else []))
        return

    print(
        "Starting the platform. The first time takes a few minutes, because it builds the images."
    )
    compose("up", "--build", "--detach", "--wait", "--quiet-pull", env=model_settings(args.live))
    platform = Platform()
    platform.sign_in()
    unit = None if args.live else platform.find()
    if unit:
        say("The sample assessment is already there")
    else:
        unit = platform.load()
    if args.check:
        platform.check(unit)
    print(f"\nReady: {URL}/assessments/{unit}/wizard")
    print("Sign in as analyst@example.com with Analyst1234! (works on this computer only)")
    if not args.live:
        print("Fixed rules answer in place of a language model. --live uses a real one.")


if __name__ == "__main__":
    main()
