from pydantic import BaseModel


class FunctionCalling(BaseModel):
    prompt: str


class FunctionDefinition(BaseModel):
    name: str
    description: str
    parameters: dict
    returns: dict


class FunctionCallResult(BaseModel):
    prompt: str
    name: str
    parameters: dict
