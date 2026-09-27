"""Prompt templates: evidence packet -> chat messages.

The prompt asks for ONE Regulatory IR (JSON). The model must pick
`termination.event` from the packet timeline ids, or "open" / "unknown";
it never writes ASP and never outputs coordinates.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from verdict.schemas.packet import EvidencePacket

SYSTEM = (
    "Bạn là bộ phân tích biển báo giao thông theo QCVN 41:2024. "
    "Từ bằng chứng được cung cấp, hãy trích xuất MỘT quy định dưới dạng JSON Regulatory IR. "
    "termination.event phải là id của một sự kiện trong timeline, hoặc \"open\" nếu quy định chưa kết thúc "
    "trong clip, hoặc \"unknown\" nếu không đủ bằng chứng. evidence liệt kê các id bạn đã dựa vào. "
    "Chỉ trả về JSON."
)

# Added only when the packet carries the QCVN subgraph (variant I4 and I4-oracle). Keeping these rules out of
# I0-I3 is what lets the X3 ablation measure the contribution of the ontology.
ONTOLOGY_RULES = (
    " Phần \"qcvn\" mô tả các biển ứng viên theo QCVN 41:2024: dùng nó để chọn semantic.sign và termination. "
    "termination.event phải là sự kiện có type nằm trong qcvn.signs[<mã biển>].extent.ends_at, và là sự kiện hợp lệ "
    "GẶP ĐẦU TIÊN sau biển (bỏ qua sự kiện có conf thấp). "
    "Nếu extent.kind là \"road_entry\" (biển không có phạm vi, không có biển hết cấm) thì termination.event = \"open\". "
    "Chỉ điền condition, scope.vehicle, scope.lane, start.offset_m khi có biển phụ tương ứng trong sign_group "
    "(S.508 thời gian, S.505a loại xe, S.504 làn, S.502 khoảng cách); nếu không, để mặc định. "
    "Nếu biển có tham số (ví dụ tốc độ trong sign_group.main.params) thì ghi vào semantic.param. "
    "Nếu có biển phụ S.501 ghi độ dài phạm vi: ghi extent.length_m; nếu quy định hết khi hết độ dài đó (trước mọi "
    "sự kiện kết thúc hợp lệ trong timeline) thì termination.event = \"length\"."
)


def system_prompt(p: EvidencePacket) -> str:
    return SYSTEM + (ONTOLOGY_RULES if p.ontology else "")


def _packet_text(p: EvidencePacket) -> Dict[str, Any]:
    body: Dict[str, Any] = {"candidate_id": p.candidate_id}
    if p.sign_group:
        body["sign_group"] = {
            "main": {k: v for k, v in p.sign_group["main"].items() if k != "crops"},
            "supplements": [{k: v for k, v in s.items() if k != "crops"} for s in p.sign_group["supplements"]],
        }
    if p.s_sign is not None:
        body["s_sign_m"] = p.s_sign
    if p.timeline:
        body["timeline"] = [{k: v for k, v in e.items() if k != "crop"} for e in p.timeline]
    if p.ontology:
        body["qcvn"] = p.ontology
    return body


def image_paths(p: EvidencePacket) -> List[str]:
    """Images attached to the message, in a fixed order the text refers to."""
    if p.frames:
        return list(p.frames)
    out: List[str] = []
    if p.sign_group:
        out += p.sign_group["main"].get("crops", [])[:1]
        for s in p.sign_group["supplements"]:
            out += s.get("crops", [])[:1]
    out += [e["crop"] for e in p.timeline if e.get("crop")]
    return out


def messages(p: EvidencePacket) -> List[Dict[str, Any]]:
    user_text = json.dumps(_packet_text(p), ensure_ascii=False, indent=1)
    return [
        {"role": "system", "content": system_prompt(p)},
        {"role": "user", "content": user_text, "images": image_paths(p)},
    ]
