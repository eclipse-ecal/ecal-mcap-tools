import typing
from functools import cached_property
from ecal.measurement.hdf5 import Meas as HDF5Meas 
from dataclasses import dataclass

def split_combined_topic_type(combined_topic_type: str) -> typing.Tuple[str, str]:
    pos = combined_topic_type.find(':')
    if pos == -1:  # no ':' found
        encoding = ""
        type_ = combined_topic_type
    else:
        encoding = combined_topic_type[:pos]
        type_ = combined_topic_type[pos+1:]
    return encoding, type_

class DataTypeInfo():
    def __init__(self, name: str = "", encoding: str = "", descriptor: bytes = b"") -> None:
        self.name = name
        if encoding == "proto":
          self.encoding = "protobuf"
        else:
          self.encoding = encoding
        self.descriptor = descriptor

    descriptor: bytes
    encoding: str
    name: str

class ChannelInfo():
    def __init__(self, topic_name: str = "", data_type_info: DataTypeInfo = None) -> None:
        self.topic_name = topic_name
        self.data_type_info = data_type_info

    topic_name: str
    data_type_info: DataTypeInfo

class DataEntry():
  def __init__(self, log_timestamp: int, publish_timestamp: int, msg: bytes, sequence_counter: int) -> None:
    self.log_timestamp = log_timestamp
    self.publish_timestamp = publish_timestamp
    self.msg = msg
    self.sequence_counter = sequence_counter

  log_timestamp: int
  publish_timestamp: int  
  msg: bytes
  sequence_counter : int


@dataclass
class InternalDataEntry():
    snd_timestamp: int
    rcv_timestamp: int
    id: int
    snd_clock: int
    channel: ChannelInfo

class SequentialMeasurementReader():
  measurement: HDF5Meas

  def __init__(self, path: str = ""):

    self.measurement = HDF5Meas(path)
    if not self.measurement.is_ok():
      raise RuntimeError(f"Failed to open measurement at {path}")
    
    self.channel_names = set(self.measurement.get_channel_names())

  @cached_property
  def channels(self) -> set[ChannelInfo]:
    channels : set[ChannelInfo] = set()

    for channel_name in self.channel_names:
      [type_encoding, type_name] = split_combined_topic_type(self.measurement.get_channel_type(channel_name))
      type_descriptor = self.measurement.get_channel_description(channel_name)
   
      channels.add(
          ChannelInfo(
            topic_name=channel_name,
            data_type_info=DataTypeInfo(
              name=type_name,
              encoding=type_encoding,
              descriptor=type_descriptor
            )
          )
        )
    return channels

  def iterate_messages(self, channels : set[str] = None) -> typing.Iterator[tuple[ChannelInfo, DataEntry]]:
    if channels is None:
      channels = self.channel_names

    active_channels = channels & self.channel_names
    all_entries: typing.List[InternalDataEntry] = []

    for channel_name in active_channels:   
      entries_info = self.measurement.get_entries_info(channel_name)
      channel = next((c for c in self.channels if c.topic_name == channel_name), None)
      for entry_info in entries_info:
          entry = InternalDataEntry(
             snd_timestamp=entry_info["snd_timestamp"],
             rcv_timestamp=entry_info["rcv_timestamp"],
             id=entry_info["id"],
             snd_clock=entry_info["snd_clock"],
             channel=channel
          )
          all_entries.append(entry)

    all_entries_sorted = sorted(all_entries, key=lambda e: e.rcv_timestamp)

    for entry in all_entries_sorted:
      yield entry.channel, DataEntry(
        log_timestamp=entry.rcv_timestamp,
        publish_timestamp=entry.snd_timestamp,
        msg=self.measurement.get_entry_data(entry.id),
        sequence_counter=entry.snd_clock
      )

