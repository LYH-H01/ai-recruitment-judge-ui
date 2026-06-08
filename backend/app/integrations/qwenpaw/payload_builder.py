"""Build payloads for qwenpaw API calls."""


def build_resume_screening_payload(
    position_type: str,
    candidate: dict,
    resume_text: str,
) -> dict:
    return {
        "agent": position_type,
        "task_type": "resume_screening",
        "candidate": candidate,
        "input": {
            "resume_text": resume_text,
        },
        "output_format": "json",
    }


def build_interview_evaluation_payload(
    position_type: str,
    round_type: str,
    candidate: dict,
    resume_report: str,
    interview_transcript: str,
) -> dict:
    return {
        "agent": position_type,
        "task_type": "interview_evaluation",
        "round_type": round_type,
        "candidate": candidate,
        "input": {
            "resume_report": resume_report,
            "interview_transcript": interview_transcript,
        },
        "output_format": "json",
    }


def build_revision_payload(
    position_type: str,
    target_type: str,
    original_report: str,
    original_result_json: dict,
    user_feedback: str,
    history_messages: list[dict],
) -> dict:
    return {
        "agent": position_type,
        "task_type": "revision",
        "target_type": target_type,
        "input": {
            "original_report": original_report,
            "original_result_json": original_result_json,
            "user_feedback": user_feedback,
            "history_messages": history_messages,
        },
        "output_format": "json",
    }
