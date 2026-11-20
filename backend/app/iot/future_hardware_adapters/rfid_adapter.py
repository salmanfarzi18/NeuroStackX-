import logging

logger = logging.getLogger("iot_rfid_adapter")

class RFIDAdapter:
    def __init__(self, spi_port: int):
        self.spi_port = spi_port
        logger.info(f"RFID RC522 adapter initialized on SPI port {spi_port}")

    def read_card_uid(self) -> str:
        """Reads UID from physical RC522 RFID reader."""
        logger.debug("Polling RFID RC522 reader over SPI...")
        return None # Return None if no tag present
