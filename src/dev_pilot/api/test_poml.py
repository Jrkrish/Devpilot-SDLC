import asyncio
from src.dev_pilot.orchestration.poml import prompt_registry, POMLOrchestrator
from src.dev_pilot.orchestration.phase_types import PhaseType

async def main():
    prompt = prompt_registry.get("ba.generate_user_stories")
    rendered = prompt.render(
        epic_key="DEV-123",
        epic_title="User Authentication System",
        epic_description="Implement OAuth2 login..."
    )

    print("Rendered Prompt:")
    print(rendered)

    orchestrator = POMLOrchestrator()

    context = {
        "epic_key": "DEV-123",
        "rendered_prompt": rendered
    }

    result = await orchestrator.execute_phase(
        phase_type=PhaseType.REQUIREMENTS,
        context=context
    )

    print("Execution Result:")
    print(result)

if __name__ == "__main__":
    asyncio.run(main())
