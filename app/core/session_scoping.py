import uuid
import os
from flask import request, redirect, session, g
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode


def setup_session_scoping(app):
    """
    Manages multi-tab session scoping without forcing artificial HTTP redirects.
    """

    def before_request_scoping():
        # Exclude static assets and webhook endpoints
        if (
            request.path.startswith("/static")
            or request.path.startswith("/webhooks")
            or request.path.startswith("/webhook")
        ):
            return

        # Only apply session scoping to authenticated/dashboard blueprints and auth screens
        scoped_prefixes = (
            "/org",
            "/platform",
            "/worker",
            "/security",
            "/campaign-express",
            "/login",
            "/register",
        )
        if not any(request.path.startswith(prefix) for prefix in scoped_prefixes):
            return

        # 1. Get tid from request (query string or form data)
        tid = request.args.get("tid") or request.form.get("tid")

        # 2. Fallback: Parse tid from Referer header if it is an AJAX or resource request
        if not tid and request.headers.get("Referer"):
            try:
                referer_parts = urlparse(request.headers.get("Referer"))
                referer_query = dict(parse_qsl(referer_parts.query))
                tid = referer_query.get("tid")
            except Exception:
                pass

        # 3. If still missing, use default tab ID instead of forcing a slow 302 HTTP redirect
        if not tid:
            tid = session.get("_default_tid") or "default"

        g.tid = tid

        # Map default _user_id to the scoped dict in session
        if "_user_ids" not in session:
            session["_user_ids"] = {}

        # Handle legacy/existing session where _user_id exists but _user_ids map is empty
        if "_user_id" in session and not session["_user_ids"]:
            session["_user_ids"][tid] = session["_user_id"]

        # Swap _user_id in session dynamically for Flask-Login based on the tab ID (tid)
        if tid in session["_user_ids"]:
            session["_user_id"] = session["_user_ids"][tid]
        else:
            # Inherit active session if another tab is already logged in for the same portal/role
            inherited_user_id = None
            target_prefix = None

            if request.path.startswith("/platform"):
                target_prefix = "platform_admin:"
            elif request.path.startswith("/org") or request.path.startswith("/worker"):
                target_prefix = "organization_user:"
            elif request.path.startswith("/campaign-express"):
                target_prefix = "campaign_express_user:"
            elif request.path.startswith("/security"):
                pre_mfa = session.get("pre_mfa_user_type")
                if pre_mfa == "platform_admin":
                    target_prefix = "platform_admin:"
                elif pre_mfa == "org_user":
                    target_prefix = "organization_user:"
                elif pre_mfa == "campaign_express":
                    target_prefix = "campaign_express_user:"

            if target_prefix and "_user_ids" in session:
                for val in session["_user_ids"].values():
                    if val and val.startswith(target_prefix):
                        inherited_user_id = val
                        break

            if inherited_user_id:
                session["_user_ids"][tid] = inherited_user_id
                session["_user_id"] = inherited_user_id
            else:
                # If tab doesn't have an assigned user and didn't inherit, fall back to current _user_id if valid
                if not session.get("_user_id"):
                    session.pop("_user_id", None)

    # Register at the very beginning of the before_request pipeline
    app.before_request_funcs.setdefault(None, []).insert(0, before_request_scoping)

    @app.after_request
    def after_request_scoping(response):
        tid = getattr(g, "tid", None)
        if tid:
            # 1. Update redirected location if it exists (only if tid is non-default)
            if response.status_code in [301, 302, 303, 307, 308]:
                location = response.headers.get("Location")
                if location and tid != "default":
                    if location.startswith("/") or location.startswith(request.host_url):
                        parts = urlparse(location)
                        is_login_redirect = (
                            any(
                                x in parts.path
                                for x in [
                                    "/login",
                                    "/register",
                                    "/forgot-password",
                                    "/verify-otp",
                                ]
                            )
                            or parts.path == "/"
                        )

                        if not is_login_redirect:
                            query = dict(parse_qsl(parts.query))
                            if "tid" not in query:
                                query["tid"] = tid
                                new_query = urlencode(query)
                                new_location = urlunparse(
                                    (
                                        parts.scheme,
                                        parts.netloc,
                                        parts.path,
                                        parts.params,
                                        new_query,
                                        parts.fragment,
                                    )
                                )
                                response.headers["Location"] = new_location

            # 2. Persist the current request's user ID back into the tab's dict slot
            if "_user_ids" not in session:
                session["_user_ids"] = {}

            if "_user_id" in session:
                session["_user_ids"][tid] = session["_user_id"]
            else:
                session["_user_ids"].pop(tid, None)

            session.modified = True

        return response
