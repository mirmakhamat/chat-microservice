import asyncio
import logging
import signal
import sys
import grpc

from app.config import settings
from app.generated import auth_pb2_grpc
from app.database.db import init_db, close_db
from app.services.auth_service import AuthServiceServicer
from app.kafka.producer import kafka_producer, close_kafka_producer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def startup_event():
    logger.info("Starting Auth Service...")

    await init_db()
    logger.info("Database connected")

    await kafka_producer.start()
    logger.info("Kafka producer started")


async def shutdown_event(server: grpc.aio.Server):
    logger.info("Shutting down Auth Service...")

    await server.stop(grace=5)
    await close_kafka_producer()
    await close_db()

    logger.info("Shutdown complete")


async def serve():
    await startup_event()

    server = grpc.aio.server()
    auth_pb2_grpc.add_AuthServiceServicer_to_server(
        AuthServiceServicer(),
        server
    )

    port = settings.GRPC_PORT
    server.add_insecure_port(f"[::]:{port}")

    await server.start()
    logger.info(f"gRPC server started on port {port}")

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    def _signal_handler():
        stop_event.set()

    loop.add_signal_handler(signal.SIGTERM, _signal_handler)
    loop.add_signal_handler(signal.SIGINT, _signal_handler)

    await stop_event.wait()
    await shutdown_event(server)


if __name__ == "__main__":
    try:
        asyncio.run(serve())
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
