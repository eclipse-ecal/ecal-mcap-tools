import argparse
import pathlib
import typing

from sequential_measurement import SequentialMeasurementReader
from mcap.reader import make_reader

from argparse import ArgumentParser
import re
import time
import csv

class BenchmarkEntry:
  def __init__(self, duration_ns: int, size_bytes: int, channel_name: str = ""):
    self.duration_ns = duration_ns
    self.size_bytes = size_bytes
    self.channel_name = channel_name

  duration_ns: int
  size_bytes: int
  channel_name: str

class BenchmarkRecorder:
  def __init__(self):
    self.records = []
    self.iteration = 0

  def record(self, entry: BenchmarkEntry):
    self.records.append({
      "iteration": self.iteration,
      "duration_ns": entry.duration_ns,
      "size_bytes": entry.size_bytes,
      "channel_name": entry.channel_name,
    })
    self.iteration += 1

  def export_to_csv(self, filename):
    fieldnames = self.records[0].keys()

    with open(filename, "w", newline="") as f:
      writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
      writer.writeheader()
      writer.writerows(self.records)

class BenchmarkeCALReader:
  def __init__(self, path: str):
    self.measurement = SequentialMeasurementReader(path)
    self.iterate = self.measurement.iterate_messages()

  def read_data(self, channels : set[str] = None) -> typing.Iterator[BenchmarkEntry]:
    while True:
      try:
        start_time_ns = time.perf_counter_ns()
        channel, data_entry = next(self.iterate)
        end_time_ns = time.perf_counter_ns()
  
        yield BenchmarkEntry(
          duration_ns=end_time_ns - start_time_ns,
          size_bytes=len(data_entry.msg),
          channel_name=channel.topic_name
        ) 
      except StopIteration:
        break     

class BenchmarkMCAPReader:  
    def __init__(self, path: str):
        self.file = open(path, "rb")
        self.measurement = make_reader(self.file)
        self.iterator = self.measurement.iter_messages()

    def read_data(self, channels: set[str] = None) -> typing.Iterator[BenchmarkEntry]:
        while True:
            try:
                start_time_ns = time.perf_counter_ns()
                _, channel, message = next(self.iterator)
                end_time_ns = time.perf_counter_ns()

                yield BenchmarkEntry(
                    duration_ns=end_time_ns - start_time_ns,
                    size_bytes=len(message.data),
                    channel_name=channel.topic
                )
            except StopIteration:
                break

def is_mcap_file(path: str) -> bool:
    p = pathlib.Path(path)
    return p.is_file() and p.suffix == ".mcap"

def main(args):
  # Create a measurement (pass either a .hdf5 file or a measurement folder)
  benchmark_recorder = BenchmarkRecorder()
  if is_mcap_file(args.input):
      print("Using MCAP reader")
      reader = BenchmarkMCAPReader(args.input)
  else:
      print("Using eCAL HDF5 reader")
      reader = BenchmarkeCALReader(args.input)


  print("Starting reading measurement...")

  for entry in reader.read_data():
      benchmark_recorder.record(entry)

  print("Reading done. Exporting results to {}".format(args.output))
  benchmark_recorder.export_to_csv(args.output)
  print("Export done.")
      
def parse_arguments():
  parser = ArgumentParser(description="Conversion Script eCAL HDF5 to MCap")
  parser.add_argument("input", help="Path to eCAL measurement as folder or file")
  parser.add_argument("-o", "--output", type=str, help="Path to csv file", required=False)
  args = parser.parse_args()    

  if not args.output:
    input_path = pathlib.Path(args.input)
    if input_path.is_dir():
      # just append .csv to make it a filename. otherwise .with_suffix will remove stuff in folder name after a '.'
      args.output = str(input_path) + ".csv"
    else:
      args.output = str(input_path.with_suffix('.csv'))

  return args

if __name__ == "__main__":
  args = parse_arguments()
  main(args)  