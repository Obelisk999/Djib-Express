from rest_framework import serializers

from accounts.models import User
from fraud.models import FraudCase, RiskAssessment
from intel.models import ThreatIntel
from wallet.models import DepositRequest, Transaction, WithdrawalRequest


class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "djib_id", "full_name", "email", "phone", "balance", "held_balance", "is_blocked", "role",
                  "created_at"]

    def get_role(self, u):
        return "analyst" if (u.is_analyst or u.is_staff) else "client"


class RiskSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiskAssessment
        fields = ["score", "rule_score", "ml_score", "decision", "hits", "rules_version", "model_version",
                  "shadow_score", "latency_ms", "serving_mode", "created_at"]


class TransactionSerializer(serializers.ModelSerializer):
    direction = serializers.SerializerMethodField()
    counterparty = serializers.SerializerMethodField()
    type_label = serializers.CharField(source="get_tx_type_display")
    status_label = serializers.CharField(source="get_status_display")

    class Meta:
        model = Transaction
        fields = ["reference", "tx_type", "type_label", "amount", "description", "status", "status_label",
                  "direction", "counterparty", "created_at"]

    def _me(self):
        return self.context["request"].user

    def get_direction(self, t):
        return "out" if t.sender_id == self._me().id else "in"

    def get_counterparty(self, t):
        other = t.receiver if t.sender_id == self._me().id else t.sender
        if other is None:
            return {"name": "Djib Express", "djib_id": None}
        return {"name": other.full_name, "djib_id": other.djib_id}


class DepositSerializer(serializers.ModelSerializer):
    class Meta:
        model = DepositRequest
        fields = ["id", "amount", "platform", "sender_number", "proof", "status", "admin_note", "created_at"]
        read_only_fields = ["status", "admin_note", "created_at"]


class WithdrawalSerializer(serializers.ModelSerializer):
    class Meta:
        model = WithdrawalRequest
        fields = ["id", "amount", "platform", "receiver_number", "status", "admin_note", "created_at"]


class CaseSerializer(serializers.ModelSerializer):
    risk = RiskSerializer(source="assessment")
    client = serializers.SerializerMethodField()
    transaction = serializers.SerializerMethodField()
    status_label = serializers.CharField(source="get_status_display")

    class Meta:
        model = FraudCase
        fields = ["id", "status", "status_label", "priority", "notes", "created_at", "resolved_at", "risk", "client",
                  "transaction"]

    def get_client(self, c):
        return {"id": c.user_id, "name": c.user.full_name, "djib_id": c.user.djib_id}

    def get_transaction(self, c):
        t = c.assessment.transaction
        if not t:
            return None
        return {"reference": t.reference, "amount": t.amount, "status": t.status, "type": t.tx_type,
                "receiver": t.receiver.djib_id if t.receiver else None, "description": t.description}


class IntelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ThreatIntel
        fields = ["id", "title", "url", "source", "published_at", "summary", "technique", "category", "severity",
                  "relevance", "indicators", "proposed_rule", "backtest", "status", "analysis_engine", "created_at"]
