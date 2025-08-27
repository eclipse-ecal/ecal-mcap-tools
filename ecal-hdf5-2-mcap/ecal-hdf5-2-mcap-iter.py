import argparse
import pathlib

from mcap.writer import Writer, CompressionType
import typing

from sequential_measurement import SequentialMeasurementReader, ChannelInfo

from argparse import ArgumentParser
import re

def main(args):
  # Create a measurement (pass either a .hdf5 file or a measurement folder)
  measurement = SequentialMeasurementReader(args.input)

  stream = open(args.output, "wb")
  writer = Writer(stream, compression=CompressionType.NONE)
 
  # Retrieve the channels in the measurement by calling measurement.channel_names
  writer.start(profile="x-custom", library="ecal-hdf5-2-mcap")

  print(args.filter)
  regex = re.compile(args.filter)

  channel_mapping : typing.Dict[ChannelInfo, any] = {}

  for channel in measurement.channels:
    schema_id = writer.register_schema(
      name=channel.data_type_info.name,
      encoding=channel.data_type_info.encoding,
      data=channel.data_type_info.descriptor
    )

    channel_id = writer.register_channel(
      schema_id=schema_id,
      topic=channel.topic_name,
      message_encoding=channel.data_type_info.encoding,
    )

    channel_mapping[channel] = channel_id

  for [channel, data_entry] in measurement.iterate_messages():
      writer.add_message(
        channel_id=channel_mapping[channel],
        log_time=data_entry.log_timestamp*1000,
        data=data_entry.msg,
        publish_time=data_entry.publish_timestamp*1000,
        sequence=data_entry.sequence_counter
      )
      
  writer.finish()
  print("Conversion done")

# Valid eCAL measurements are either a folder path or a path to a .hdf5 file.
def ecal_hdf5_meas(astring):
    path = pathlib.Path(astring)
    exists =  path.exists()
    folder_or_hdf5 = path.is_dir() or path.suffix == ".hdf5"
    if not (exists and folder_or_hdf5):
        raise argparse.ArgumentTypeError("{} is not a valid eCAL measurement. Please make sure that the path exists and that it is either a folder or a '.hdf5' file.".format(astring))  # or TypeError, or `argparse.ArgumentTypeError
    return astring


def parse_arguments():
  parser = ArgumentParser(description="Conversion Script eCAL HDF5 to MCap")
  parser.add_argument("input", type=ecal_hdf5_meas, help="Path to eCAL measurement as folder or file")
  parser.add_argument("-o", "--output", type=str, help="Path to converted measurement", required=False)
  parser.add_argument("-f", "--filter", type=str, help="Keep only channels which match the given regular expression. By default, all channels are converted.", required=False, default=".*")
  
  args = parser.parse_args()    
  
  # if no output is given, use input.mcap as output file
  if not args.output:
    input_path = pathlib.Path(args.input)
    if input_path.is_dir():
      # just append .mcap to make it a filename. otherwise .with_suffix will remove stuff in folder name after a '.'
      args.output = str(input_path) + ".mcap"
    else:
      args.output = str(input_path.with_suffix('.mcap'))
  
  return args


if __name__ == "__main__":
  args = parse_arguments()
  main(args)  