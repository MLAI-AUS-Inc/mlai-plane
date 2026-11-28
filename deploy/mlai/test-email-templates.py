#!/usr/bin/env python3
# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

"""Render MLAI Plane emails with synthetic data and verify both body parts."""

import importlib.util
from pathlib import Path
import unittest

from django.conf import settings
from django.template import Context, Engine

API = Path(__file__).resolve().parents[2] / "apps/api"
settings.configure(USE_I18N=False)
engine = Engine(dirs=[API / "templates"])
spec = importlib.util.spec_from_file_location("plane_email", API / "plane/utils/email.py")
plane_email = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plane_email)

EMAIL = "member@example.com"
URL = "https://plane.example.com/action?a=example&b=sample"
PREFERENCES = "https://plane.example.com/settings/notifications/"
ISSUE = {
    "issue": {"issue_identifier": "DEMO-13", "name": "Test email"},
    "issue_url": URL,
    "entity_type": "issue",
    "project_url": "https://plane.example.com/project",
    "user_preference": PREFERENCES,
    "receiver": {"email": EMAIL},
    "workspace": "demo",
    "project": "Example & project",
    "actors_involved": 1,
    "summary": "Updated by",
    "data": [{
        "actor_detail": {"first_name": "Alex"},
        "changes": {"labels": {"new_value": ["Test"], "old_value": []}},
    }],
}


class EmailTemplateTests(unittest.TestCase):
    def test_all_outbound_templates_render(self):
        cases = (
            ("auth/forgot_password", {"forgot_password_url": URL}, "Reset password", True),
            ("auth/magic_signin", {"code": "123456"}, "123456", False),
            ("exports/analytics", {}, "CSV file", False),
            ("invitations/project_invitation", {"project_name": "Example & project", "invitation_url": URL},
             "Accept invitation", True),
            ("invitations/workspace_invitation", {"workspace_name": "Example workspace", "abs_url": URL},
             "Accept invitation", True),
            ("notifications/project_addition", {"project_name": "Example project", "project_url": URL},
             "Go to project", True),
            ("notifications/issue-updates", ISSUE, "View issue", True),
            ("notifications/webhook-deactivate", {"message": "The webhook failed.", "webhook_url": URL},
             "The webhook failed.", True),
            ("user/email_updated", {}, EMAIL, False),
            ("user/user_activation", {"profile_url": URL}, "Go to MLAI Plane", True),
            ("user/user_deactivation", {"login_url": URL}, "Reactivate account", True),
            ("test_email", {}, "can deliver email", False),
        )
        for name, context, copy, action in cases:
            with self.subTest(template=name):
                html = self.render(name, context)
                text = plane_email.generate_plain_text_from_html(html)
                self.assertIn("/mlai-roo.png", html)
                self.assertIn("MLAI Plane", text)
                self.assertIn(copy, text)
                self.assertEqual('href="' + URL.replace("&", "&amp;") + '"' in html, action)
                self.assertEqual(URL in text, action)

    def test_issue_preferences_and_comment_remain_visible(self):
        html = self.render("notifications/issue-updates", {
            **ISSUE,
            "comments": [{
                "actor_detail": {"first_name": "Alex"},
                "actor_comments": {"new_value": ["A test comment"]},
            }],
        })
        self.assertIn(PREFERENCES, html)
        self.assertIn("A test comment", html)
        self.assertIn("Example &amp; project", html)

    def render(self, name, context):
        return engine.get_template(f"emails/{name}.html").render(Context({"email": EMAIL, **context}))


if __name__ == "__main__":
    unittest.main()
