
"""
Request Tracking Models
----------------------
These models provide a robust, auditable, and extensible structure for tracking the full lifecycle of automation requests.

Key features:
	- Tracks every status and step of a request (received, validation, execution, etc.)
	- Logs all status changes and validation checks with timestamps and details
	- Maintains a full audit log for compliance and UI timeline visualization
	- Designed to be generic and reusable across multiple applications
"""

# --- Begin Request Tracker Models ---


# Imports
import enum
import uuid
from sqlalchemy import (
	Column, String, DateTime, ForeignKey, JSON, Enum, func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base

# Base class
Base = declarative_base()

# Status Enum
class RequestStatus(enum.Enum):
	"""
	Enum for all possible statuses in the request lifecycle.
	Extend as needed for new workflow steps.
	"""
	RECEIVED = "received"
	PRE_VALIDATION_STARTED = "pre_validation_started"
	PRE_VALIDATION_PASSED = "pre_validation_passed"
	PRE_VALIDATION_FAILED = "pre_validation_failed"
	POST_VALIDATION_STARTED = "post_validation_started"
	POST_VALIDATION_PASSED = "post_validation_passed"
	POST_VALIDATION_FAILED = "post_validation_failed"
	VALIDATION_PASSED = "validation_passed"
	VALIDATION_FAILED = "validation_failed"
	SENT_TO_CELERY = "sent_to_celery"
	ANSIBLE_TRIGGERED = "ansible_triggered"
	ANSIBLE_SUCCESS = "ansible_success"
	ANSIBLE_FAILED = "ansible_failed"
	COMPLETED = "completed"
	FAILED = "failed"
	# Add more as needed


# Main Request Model
from sqlalchemy import Index

class Request(Base):
	"""
	Main request model.
	Stores request metadata, current status, validation checks, and relationships to status history and audit logs.
	Provides methods for updating status, logging audits, validation checks, and calculating progress.

	Note: Each application can define its own status values and validation checks as needed, but should keep the table structure identical for unified monitoring.
	"""


	__tablename__ = "requests"
	__table_args__ = (
		Index('ix_requests_status', 'status'),
		Index('ix_requests_created_at', 'created_at'),
		Index('ix_requests_requested_by', 'requested_by'),
		Index('ix_requests_request_type', 'request_type'),
	)

	id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, unique=True, nullable=False)
	request_type = Column(String, nullable=False)
	requested_by = Column(String, nullable=False)
	created_at = Column(DateTime, server_default=func.now())
	details = Column(JSON, nullable=True)  # Store request payload or metadata
	status = Column(Enum(RequestStatus), default=RequestStatus.RECEIVED)
	pre_validation_checks = Column(JSON, nullable=True)   # List of pre-validation checks performed and their results
	post_validation_checks = Column(JSON, nullable=True)  # List of post-validation checks performed and their results

	status_history = relationship("RequestStatusHistory", back_populates="request", cascade="all, delete-orphan")
	audit_logs = relationship("RequestAuditLog", back_populates="request", cascade="all, delete-orphan")

	def get_progress(self):
		"""
		Returns the completion percentage of the request based on status history.
		Adjust the steps list to match your workflow.
		"""
		steps = [
			RequestStatus.RECEIVED,
			RequestStatus.PRE_VALIDATION_PASSED,
			RequestStatus.POST_VALIDATION_PASSED,
			RequestStatus.SENT_TO_CELERY,
			RequestStatus.ANSIBLE_TRIGGERED,
			RequestStatus.ANSIBLE_SUCCESS,
			RequestStatus.COMPLETED
		]
		completed = set(h.status for h in self.status_history if h.status in steps)
		progress = (len(completed) / len(steps)) * 100 if steps else 0
		return round(progress)

	def update_status(self, session, new_status, message=None, data=None, performed_by=None):
		"""
		Update the request status, log the status change, and add an audit log entry.
		"""
		self.status = new_status
		status_entry = RequestStatusHistory(
			request_id=self.id,
			status=new_status,
			message=message,
			data=data,
			performed_by=performed_by
		)
		session.add(status_entry)
		self.log_audit(
			session,
			action="status_update",
			details={
				"status": new_status.name if hasattr(new_status, 'name') else str(new_status),
				"message": message,
				"data": data
			},
			performed_by=performed_by
		)

	def log_audit(self, session, action, details=None, performed_by=None):
		"""
		Log an audit event for this request.
		"""
		audit_entry = RequestAuditLog(
			request_id=self.id,
			action=action,
			details=details,
			performed_by=performed_by
		)
		session.add(audit_entry)

	def add_validation_check(self, session, check_type, check_result, check_details, performed_by=None):
		"""
		Log a pre- or post-validation check and audit it.
		check_type: 'pre' or 'post'
		check_result: 'passed' or 'failed'
		check_details: dict with details of the check
		"""
		field = 'pre_validation_checks' if check_type == 'pre' else 'post_validation_checks'
		checks = getattr(self, field) or []
		checks.append({
			"result": check_result,
			"details": check_details,
			"timestamp": str(func.now())
		})
		setattr(self, field, checks)
		self.log_audit(
			session,
			action=f"{check_type}_validation_{check_result}",
			details=check_details,
			performed_by=performed_by
		)

# Status History Model
class RequestStatusHistory(Base):
	"""
	Stores every status change for a request, with message, data, who performed it, and timestamp.
	Used for timeline visualization and audit.
	"""


	__tablename__ = "request_status_history"
	__table_args__ = (
		Index('ix_status_history_request_id', 'request_id'),
		Index('ix_status_history_status', 'status'),
		Index('ix_status_history_timestamp', 'timestamp'),
	)

	id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, unique=True, nullable=False)
	request_id = Column(UUID(as_uuid=True), ForeignKey("requests.id"), nullable=False)
	status = Column(Enum(RequestStatus), nullable=False)
	message = Column(String, nullable=True)  # Details about the status update
	data = Column(JSON, nullable=True)       # Any extra data for the event
	performed_by = Column(String, nullable=True)  # Who performed this status update
	timestamp = Column(DateTime, server_default=func.now())
	request = relationship("Request", back_populates="status_history")

# Audit Log Model
class RequestAuditLog(Base):
	"""
	Audit log for every action/change on the request for full traceability and compliance.
	Stores action type, details, who performed it, and timestamp.
	"""


	__tablename__ = "request_audit_log"
	__table_args__ = (
		Index('ix_auditlog_request_id', 'request_id'),
		Index('ix_auditlog_action', 'action'),
		Index('ix_auditlog_timestamp', 'timestamp'),
	)

	id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, unique=True, nullable=False)
	request_id = Column(UUID(as_uuid=True), ForeignKey("requests.id"), nullable=False)
	action = Column(String, nullable=False)  # e.g., "status_update", "validation_check", etc.
	details = Column(JSON, nullable=True)    # Details of the action (what was checked, results, etc.)
	performed_by = Column(String, nullable=True)
	timestamp = Column(DateTime, server_default=func.now())
	request = relationship("Request", back_populates="audit_logs")

# --- End Request Tracker Models ---
# Database models
