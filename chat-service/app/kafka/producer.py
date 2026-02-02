import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaError

from app.config import settings

logger = logging.getLogger(__name__)


class KafkaProducerManager:
    
    def __init__(self):
        self.producer: Optional[AIOKafkaProducer] = None
        self._is_connected = False
    
    async def start(self):
        try:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                request_timeout_ms=30000,
                compression_type='gzip',
            )
        
            await self.producer.start()
            self._is_connected = True
            
        except KafkaError as e:
            logger.error(f"Kafka connection error: {e}")
            self._is_connected = False
            
        except Exception as e:
            logger.error(f"Unexpected error starting Kafka: {e}", exc_info=True)
            self._is_connected = False
    
    async def stop(self):
        if self.producer:
            try:
                await self.producer.stop()
                self._is_connected = False
            except Exception as e:
                logger.error(f"Error stopping Kafka producer: {e}")
    
    async def send_event(
        self,
        topic: str,
        event: Dict[str, Any],
        key: Optional[str] = None
    ) -> bool:
        if not self._is_connected or not self.producer:
            return False
        
        try:
            future = await self.producer.send(
                topic=topic,
                value=event,
                key=key
            )
            
            record_metadata = await future
            
            logger.debug(
                f"Event sent to Kafka: topic={topic}, "
                f"partition={record_metadata.partition}, "
                f"offset={record_metadata.offset}"
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Unexpected error sending to Kafka: {e}", exc_info=True)
            return False
    
    @property
    def is_connected(self) -> bool:
        return self._is_connected


kafka_producer = KafkaProducerManager()


async def publish_event(
    topic: str,
    event_type: str,
    data: Dict[str, Any],
    key: Optional[str] = None
) -> bool:
    event = {
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": data,
        "service": settings.SERVICE_NAME,
    }
    
    return await kafka_producer.send_event(
        topic=topic,
        event=event,
        key=key
    )

async def close_kafka_producer():
    await kafka_producer.stop()
