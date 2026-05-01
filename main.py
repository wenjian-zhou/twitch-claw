import asyncio
from src.config import load_config
from src.auth import TokenManager
from src.api import TwitchAPI
from src.orchestrator import Orchestrator


async def main():
    config = load_config()
    async with TokenManager(config.twitch.client_id, config.twitch.client_secret) as auth:
        async with TwitchAPI(auth) as api:
            orchestrator = Orchestrator(config, api)
            try:
                await orchestrator.run()
            except KeyboardInterrupt:
                pass
            finally:
                await orchestrator.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
