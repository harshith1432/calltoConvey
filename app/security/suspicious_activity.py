import sys
from datetime import datetime, timedelta
from flask import request, session, g
from app.extensions import db
from app.models.security import ActiveSession, SuspiciousActivity, SecurityAuditLog
from app.security.session_manager import SessionManager


class SuspiciousActivityMonitor:
    @staticmethod
    def monitor_current_request(user_id, user_type):
        """
        Monitors the current request for suspicious patterns (like IP switching or session hijacking).
        Reuses cached active session in flask.g to avoid redundant database roundtrips.
        """
        token = session.get("_session_token")
        if not token:
            return True

        # Reuse session object already loaded in SessionManager.enforce_session_timeout
        active_sess = getattr(g, "_active_session", None)
        if not active_sess:
            active_sess = ActiveSession.query.filter_by(session_token=token).first()
            if not active_sess:
                return True
            g._active_session = active_sess

        current_ip = request.remote_addr

        # 1. Detect Session Hijacking / IP Spoofing
        if active_sess.ip_address and active_sess.ip_address != current_ip:
            is_local_switch = (current_ip in ["127.0.0.1", "::1"]) and (
                active_sess.ip_address in ["127.0.0.1", "::1"]
            )

            if not is_local_switch:
                sys.stderr.write(
                    f"[SECURITY WARNING] IP switch detected for user {user_id} ({user_type})! Session IP: {active_sess.ip_address}, Request IP: {current_ip}\n"
                )

                s = SuspiciousActivity(
                    user_id=user_id,
                    user_type=user_type,
                    ip_address=current_ip,
                    activity_type="session_ip_mismatch",
                    details=f"Active session IP switch detected. Session IP: {active_sess.ip_address}, Request IP: {current_ip}. Terminating session for security.",
                )
                db.session.add(s)
                SessionManager.logout_and_clean()
                db.session.commit()
                return False

        return True
