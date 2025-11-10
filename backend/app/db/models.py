from pydantic import BaseModel

class SensorData(BaseModel):
    temperature: float
    humidity: float
    soil: float
    pump_status: bool

class ControlRequest(BaseModel):
    mode: str
    low_threshold: int
    high_threshold: int
    pump_status: bool