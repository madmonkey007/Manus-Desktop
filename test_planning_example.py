# test_planning_example.py
"""
Test script for PlanningWithFilesTool
Demonstrates the three-phase workflow
"""
import asyncio
from app.agent.manus import Manus
from app.logger import logger


async def test_planning_workflow():
    """Test the complete planning workflow"""

    # Create Manus agent
    agent = await Manus.create()

    # Complex task that will trigger planning-with-files
    task = """
    Create a FastAPI REST API with the following features:
    1. User authentication (JWT)
    2. CRUD operations for a Resource (e.g., Products)
    3. Database integration with SQLAlchemy
    4. API documentation with Swagger
    5. Unit tests with pytest

    The API should follow best practices and be production-ready.
    """

    logger.info("🚀 Starting complex task with planning-with-files...")
    logger.info(f"Task: {task}")

    # Run the agent - it will automatically use planning_with_files
    try:
        await agent.run(task)
        logger.info("✅ Task completed!")

        # Show what files were created
        import os
        logger.info("\n📁 Planning files created:")
        for filename in ["task_plan.md", "findings.md", "progress.md"]:
            if os.path.exists(filename):
                size = os.path.getsize(filename)
                logger.info(f"  ✅ {filename} ({size} bytes)")
            else:
                logger.info(f"  ❌ {filename} (not created)")

    except KeyboardInterrupt:
        logger.warning("⚠️ Task interrupted by user")
    except Exception as e:
        logger.error(f"❌ Error: {e}")


if __name__ == "__main__":
    asyncio.run(test_planning_workflow())
