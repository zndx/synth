from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class EngineStatusRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class EngineStatusReply(_message.Message):
    __slots__ = ("project", "version", "capabilities")
    PROJECT_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    CAPABILITIES_FIELD_NUMBER: _ClassVar[int]
    project: str
    version: str
    capabilities: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, project: _Optional[str] = ..., version: _Optional[str] = ..., capabilities: _Optional[_Iterable[str]] = ...) -> None: ...

class TransportRequest(_message.Message):
    __slots__ = ("action", "bpm", "pattern")
    ACTION_FIELD_NUMBER: _ClassVar[int]
    BPM_FIELD_NUMBER: _ClassVar[int]
    PATTERN_FIELD_NUMBER: _ClassVar[int]
    action: str
    bpm: float
    pattern: str
    def __init__(self, action: _Optional[str] = ..., bpm: _Optional[float] = ..., pattern: _Optional[str] = ...) -> None: ...

class TransportReply(_message.Message):
    __slots__ = ("rolling",)
    ROLLING_FIELD_NUMBER: _ClassVar[int]
    rolling: bool
    def __init__(self, rolling: _Optional[bool] = ...) -> None: ...

class ListAgendaRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class AgendaItem(_message.Message):
    __slots__ = ("id", "title", "detail", "kind", "state", "target", "evidence")
    ID_FIELD_NUMBER: _ClassVar[int]
    TITLE_FIELD_NUMBER: _ClassVar[int]
    DETAIL_FIELD_NUMBER: _ClassVar[int]
    KIND_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    TARGET_FIELD_NUMBER: _ClassVar[int]
    EVIDENCE_FIELD_NUMBER: _ClassVar[int]
    id: str
    title: str
    detail: str
    kind: str
    state: str
    target: _containers.RepeatedScalarFieldContainer[str]
    evidence: str
    def __init__(self, id: _Optional[str] = ..., title: _Optional[str] = ..., detail: _Optional[str] = ..., kind: _Optional[str] = ..., state: _Optional[str] = ..., target: _Optional[_Iterable[str]] = ..., evidence: _Optional[str] = ...) -> None: ...

class ListAgendaReply(_message.Message):
    __slots__ = ("items", "current")
    ITEMS_FIELD_NUMBER: _ClassVar[int]
    CURRENT_FIELD_NUMBER: _ClassVar[int]
    items: _containers.RepeatedCompositeFieldContainer[AgendaItem]
    current: str
    def __init__(self, items: _Optional[_Iterable[_Union[AgendaItem, _Mapping]]] = ..., current: _Optional[str] = ...) -> None: ...

class ProbeItemRequest(_message.Message):
    __slots__ = ("id",)
    ID_FIELD_NUMBER: _ClassVar[int]
    id: str
    def __init__(self, id: _Optional[str] = ...) -> None: ...

class ProbeItemReply(_message.Message):
    __slots__ = ("item",)
    ITEM_FIELD_NUMBER: _ClassVar[int]
    item: AgendaItem
    def __init__(self, item: _Optional[_Union[AgendaItem, _Mapping]] = ...) -> None: ...

class ConfirmItemRequest(_message.Message):
    __slots__ = ("id", "satisfied")
    ID_FIELD_NUMBER: _ClassVar[int]
    SATISFIED_FIELD_NUMBER: _ClassVar[int]
    id: str
    satisfied: bool
    def __init__(self, id: _Optional[str] = ..., satisfied: _Optional[bool] = ...) -> None: ...

class ConfirmItemReply(_message.Message):
    __slots__ = ("item",)
    ITEM_FIELD_NUMBER: _ClassVar[int]
    item: AgendaItem
    def __init__(self, item: _Optional[_Union[AgendaItem, _Mapping]] = ...) -> None: ...

class PopupRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class PopupReply(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class DeviceStatusRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class DeviceStatusReply(_message.Message):
    __slots__ = ("connected", "firmware_version", "usb_vid", "usb_pid", "cables")
    CONNECTED_FIELD_NUMBER: _ClassVar[int]
    FIRMWARE_VERSION_FIELD_NUMBER: _ClassVar[int]
    USB_VID_FIELD_NUMBER: _ClassVar[int]
    USB_PID_FIELD_NUMBER: _ClassVar[int]
    CABLES_FIELD_NUMBER: _ClassVar[int]
    connected: bool
    firmware_version: str
    usb_vid: int
    usb_pid: int
    cables: int
    def __init__(self, connected: _Optional[bool] = ..., firmware_version: _Optional[str] = ..., usb_vid: _Optional[int] = ..., usb_pid: _Optional[int] = ..., cables: _Optional[int] = ...) -> None: ...

class StreamScreenRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ScreenFrame(_message.Message):
    __slots__ = ("kind", "payload", "offset")
    class Kind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        KIND_UNSPECIFIED: _ClassVar[ScreenFrame.Kind]
        OLED_FULL: _ClassVar[ScreenFrame.Kind]
        OLED_DELTA: _ClassVar[ScreenFrame.Kind]
        SEVEN_SEG: _ClassVar[ScreenFrame.Kind]
    KIND_UNSPECIFIED: ScreenFrame.Kind
    OLED_FULL: ScreenFrame.Kind
    OLED_DELTA: ScreenFrame.Kind
    SEVEN_SEG: ScreenFrame.Kind
    KIND_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    OFFSET_FIELD_NUMBER: _ClassVar[int]
    kind: ScreenFrame.Kind
    payload: bytes
    offset: int
    def __init__(self, kind: _Optional[_Union[ScreenFrame.Kind, str]] = ..., payload: _Optional[bytes] = ..., offset: _Optional[int] = ...) -> None: ...

class StreamDebugLogRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class DebugLogLine(_message.Message):
    __slots__ = ("line",)
    LINE_FIELD_NUMBER: _ClassVar[int]
    line: str
    def __init__(self, line: _Optional[str] = ...) -> None: ...

class FsDirRequest(_message.Message):
    __slots__ = ("path",)
    PATH_FIELD_NUMBER: _ClassVar[int]
    path: str
    def __init__(self, path: _Optional[str] = ...) -> None: ...

class FsDirReply(_message.Message):
    __slots__ = ("entries",)
    class Entry(_message.Message):
        __slots__ = ("name", "is_dir", "size")
        NAME_FIELD_NUMBER: _ClassVar[int]
        IS_DIR_FIELD_NUMBER: _ClassVar[int]
        SIZE_FIELD_NUMBER: _ClassVar[int]
        name: str
        is_dir: bool
        size: int
        def __init__(self, name: _Optional[str] = ..., is_dir: _Optional[bool] = ..., size: _Optional[int] = ...) -> None: ...
    ENTRIES_FIELD_NUMBER: _ClassVar[int]
    entries: _containers.RepeatedCompositeFieldContainer[FsDirReply.Entry]
    def __init__(self, entries: _Optional[_Iterable[_Union[FsDirReply.Entry, _Mapping]]] = ...) -> None: ...

class FsReadRequest(_message.Message):
    __slots__ = ("path",)
    PATH_FIELD_NUMBER: _ClassVar[int]
    path: str
    def __init__(self, path: _Optional[str] = ...) -> None: ...

class FsChunk(_message.Message):
    __slots__ = ("data",)
    DATA_FIELD_NUMBER: _ClassVar[int]
    data: bytes
    def __init__(self, data: _Optional[bytes] = ...) -> None: ...

class FsWriteChunk(_message.Message):
    __slots__ = ("path", "data")
    PATH_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    path: str
    data: bytes
    def __init__(self, path: _Optional[str] = ..., data: _Optional[bytes] = ...) -> None: ...

class FsWriteReply(_message.Message):
    __slots__ = ("bytes_written",)
    BYTES_WRITTEN_FIELD_NUMBER: _ClassVar[int]
    bytes_written: int
    def __init__(self, bytes_written: _Optional[int] = ...) -> None: ...

class FsOpRequest(_message.Message):
    __slots__ = ("op", "path", "target")
    class Op(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        OP_UNSPECIFIED: _ClassVar[FsOpRequest.Op]
        DELETE: _ClassVar[FsOpRequest.Op]
        MKDIR: _ClassVar[FsOpRequest.Op]
        RENAME: _ClassVar[FsOpRequest.Op]
        COPY: _ClassVar[FsOpRequest.Op]
        MOVE: _ClassVar[FsOpRequest.Op]
        UTIME: _ClassVar[FsOpRequest.Op]
    OP_UNSPECIFIED: FsOpRequest.Op
    DELETE: FsOpRequest.Op
    MKDIR: FsOpRequest.Op
    RENAME: FsOpRequest.Op
    COPY: FsOpRequest.Op
    MOVE: FsOpRequest.Op
    UTIME: FsOpRequest.Op
    OP_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    TARGET_FIELD_NUMBER: _ClassVar[int]
    op: FsOpRequest.Op
    path: str
    target: str
    def __init__(self, op: _Optional[_Union[FsOpRequest.Op, str]] = ..., path: _Optional[str] = ..., target: _Optional[str] = ...) -> None: ...

class FsOpReply(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SendMidiRequest(_message.Message):
    __slots__ = ("cable", "data")
    CABLE_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    cable: int
    data: bytes
    def __init__(self, cable: _Optional[int] = ..., data: _Optional[bytes] = ...) -> None: ...

class SendMidiReply(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ListAdaptersRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ListAdaptersReply(_message.Message):
    __slots__ = ("adapters",)
    class Adapter(_message.Message):
        __slots__ = ("name", "binary_present", "key_present", "endpoint_resolved")
        NAME_FIELD_NUMBER: _ClassVar[int]
        BINARY_PRESENT_FIELD_NUMBER: _ClassVar[int]
        KEY_PRESENT_FIELD_NUMBER: _ClassVar[int]
        ENDPOINT_RESOLVED_FIELD_NUMBER: _ClassVar[int]
        name: str
        binary_present: bool
        key_present: bool
        endpoint_resolved: bool
        def __init__(self, name: _Optional[str] = ..., binary_present: _Optional[bool] = ..., key_present: _Optional[bool] = ..., endpoint_resolved: _Optional[bool] = ...) -> None: ...
    ADAPTERS_FIELD_NUMBER: _ClassVar[int]
    adapters: _containers.RepeatedCompositeFieldContainer[ListAdaptersReply.Adapter]
    def __init__(self, adapters: _Optional[_Iterable[_Union[ListAdaptersReply.Adapter, _Mapping]]] = ...) -> None: ...

class OpenSessionRequest(_message.Message):
    __slots__ = ("adapter", "session_id", "workspace")
    ADAPTER_FIELD_NUMBER: _ClassVar[int]
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    WORKSPACE_FIELD_NUMBER: _ClassVar[int]
    adapter: str
    session_id: str
    workspace: str
    def __init__(self, adapter: _Optional[str] = ..., session_id: _Optional[str] = ..., workspace: _Optional[str] = ...) -> None: ...

class OpenSessionReply(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class PromptRequest(_message.Message):
    __slots__ = ("session_id", "prompt")
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    PROMPT_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    prompt: str
    def __init__(self, session_id: _Optional[str] = ..., prompt: _Optional[str] = ...) -> None: ...

class SessionUpdate(_message.Message):
    __slots__ = ("text", "permission", "usage", "done")
    TEXT_FIELD_NUMBER: _ClassVar[int]
    PERMISSION_FIELD_NUMBER: _ClassVar[int]
    USAGE_FIELD_NUMBER: _ClassVar[int]
    DONE_FIELD_NUMBER: _ClassVar[int]
    text: str
    permission: PermissionRequest
    usage: Usage
    done: bool
    def __init__(self, text: _Optional[str] = ..., permission: _Optional[_Union[PermissionRequest, _Mapping]] = ..., usage: _Optional[_Union[Usage, _Mapping]] = ..., done: _Optional[bool] = ...) -> None: ...

class PermissionRequest(_message.Message):
    __slots__ = ("request_id", "description")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    description: str
    def __init__(self, request_id: _Optional[str] = ..., description: _Optional[str] = ...) -> None: ...

class Usage(_message.Message):
    __slots__ = ("input_tokens", "output_tokens")
    INPUT_TOKENS_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_TOKENS_FIELD_NUMBER: _ClassVar[int]
    input_tokens: int
    output_tokens: int
    def __init__(self, input_tokens: _Optional[int] = ..., output_tokens: _Optional[int] = ...) -> None: ...

class RespondPermissionRequest(_message.Message):
    __slots__ = ("session_id", "request_id", "approve")
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    APPROVE_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    request_id: str
    approve: bool
    def __init__(self, session_id: _Optional[str] = ..., request_id: _Optional[str] = ..., approve: _Optional[bool] = ...) -> None: ...

class RespondPermissionReply(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SetSessionModelRequest(_message.Message):
    __slots__ = ("session_id", "model")
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    MODEL_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    model: str
    def __init__(self, session_id: _Optional[str] = ..., model: _Optional[str] = ...) -> None: ...

class SetSessionModelReply(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class CloseSessionRequest(_message.Message):
    __slots__ = ("session_id",)
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    def __init__(self, session_id: _Optional[str] = ...) -> None: ...

class CloseSessionReply(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
