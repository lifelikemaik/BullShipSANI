"""
Allow running the eval harness as a module: python -m eval
"""

import asyncio
from .run import main

if __name__ == "__main__":
    asyncio.run(main())
