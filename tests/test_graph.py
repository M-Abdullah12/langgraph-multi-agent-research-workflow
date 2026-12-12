from app.graph import route_after_critic


def test_critic_can_route_back_to_research():
    assert route_after_critic(
        {"critic_action": "request_research", "revision_count": 1}
    ) == "research"


def test_critic_can_route_back_to_analysis():
    assert route_after_critic(
        {"critic_action": "request_analysis", "revision_count": 2}
    ) == "analysis"


def test_critic_approval_routes_to_writer():
    assert route_after_critic(
        {"critic_action": "approve", "revision_count": 0}
    ) == "writer"


def test_revision_limit_routes_to_writer():
    assert route_after_critic(
        {"critic_action": "request_research", "revision_count": 3},
        max_revision_cycles=2,
    ) == "writer"
