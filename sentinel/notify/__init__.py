"""Bildirim katmanı: durum raporu üretimi, onay akışı ve e-posta gönderimi."""
from .approval_mail import build_approval_mail, decision_page
from .approvals import (ApprovalError, ApprovalRequest, create_request, decide,
                        get_request, purge_expired, stats, valid_email)
from .mailer import (MailConfig, MailError, mail_configured,
                     resolve_backend, send_mail)
from .status_report import StatusReport, build_status_report

__all__ = ["MailConfig", "MailError", "send_mail",
           "mail_configured", "resolve_backend",
           "StatusReport", "build_status_report",
           "ApprovalError", "ApprovalRequest", "create_request", "decide",
           "get_request", "purge_expired", "stats", "valid_email",
           "build_approval_mail", "decision_page"]
