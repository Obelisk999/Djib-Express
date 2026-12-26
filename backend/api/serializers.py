from rest_framework import serializers

from accounts.models import User
from fraud.models import RiskAssessment
from intel.models import ThreatIntel
from transactions.models import AnomalyAlert, DepositRequest, Transaction, WithdrawalRequest


class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "djib_id", "full_name", "email", "phone", "address", "balance", "held_balance", "is_blocked",
                  "blocked_reason", "is_frozen", "frozen_balance", "frozen_at", "role", "created_at"]

    def get_role(self, u):
        return "admin" if u.is_controller else "client"


class RiskSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiskAssessment
        fields = ["score", "rule_score", "ml_score", "decision", "hits", "rules_version", "model_version",
                  "shadow_score", "latency_ms", "serving_mode", "created_at"]


class TransactionSerializer(serializers.ModelSerializer):
    direction = serializers.SerializerMethodField()
    counterparty = serializers.SerializerMethodField()
    type_label = serializers.CharField(source="get_transaction_type_display")
    status_label = serializers.CharField(source="get_status_display")

    class Meta:
        model = Transaction
        fields = ["id", "reference", "transaction_type", "type_label", "amount", "description", "status",
                  "status_label", "is_anomaly", "anomaly_score", "direction", "counterparty", "created_at"]

    def _me(self):
        req = self.context.get("request")
        return req.user if req else None

    def get_direction(self, t):
        me = self._me()
        if me is None or me.is_controller:
            return "out" if t.sender_id else "in"
        return "out" if t.sender_id == me.id else "in"

    def get_counterparty(self, t):
        me = self._me()
        other = t.receiver if (me and t.sender_id == me.id) else (t.sender or t.receiver)
        if other is None:
            return {"name": "Djib Express", "djib_id": None}
        return {"name": other.full_name, "djib_id": other.djib_id}


class DepositSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = DepositRequest
        fields = ["id", "user", "amount", "platform", "sender_number", "screenshot", "status", "admin_note",
                  "created_at", "processed_at"]
        read_only_fields = ["status", "admin_note", "created_at", "processed_at"]
        extra_kwargs = {"screenshot": {"required": True}}

    def get_user(self, d):
        return {"id": d.user_id, "name": d.user.full_name, "djib_id": d.user.djib_id}

    def validate_amount(self, v):
        if v <= 0:
            raise serializers.ValidationError("Le montant doit être positif.")
        return v


class WithdrawalSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    risk = serializers.SerializerMethodField()

    class Meta:
        model = WithdrawalRequest
        fields = ["id", "user", "amount", "platform", "receiver_number", "status", "admin_note", "created_at",
                  "processed_at", "risk"]

    def get_user(self, w):
        return {"id": w.user_id, "name": w.user.full_name, "djib_id": w.user.djib_id}

    def get_risk(self, w):
        ra = getattr(w.transaction, "risk", None) if w.transaction_id else None
        return {"score": ra.score, "decision": ra.decision} if ra else None


class AlertSerializer(serializers.ModelSerializer):
    risk = RiskSerializer(source="assessment")
    client = serializers.SerializerMethodField()
    transaction = serializers.SerializerMethodField()
    status_label = serializers.CharField(source="get_status_display")

    class Meta:
        model = AnomalyAlert
        fields = ["id", "status", "status_label", "decision", "priority", "score", "reason", "notes",
                  "created_at", "resolved_at", "risk", "client", "transaction"]

    def get_client(self, a):
        return {"id": a.user_id, "name": a.user.full_name, "djib_id": a.user.djib_id}

    def get_transaction(self, a):
        t = a.transaction
        if not t:
            return None
        return {"reference": t.reference, "amount": t.amount, "status": t.status, "type": t.transaction_type,
                "receiver": t.receiver.djib_id if t.receiver else None, "description": t.description}


class IntelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ThreatIntel
        fields = ["id", "title", "url", "source", "published_at", "summary", "technique", "category", "severity",
                  "relevance", "indicators", "proposed_rule", "backtest", "status", "analysis_engine", "created_at"]
