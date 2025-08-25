import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
import pathlib

from argparse import ArgumentParser

def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    # Convert 'iteration', 'duration_ns', and 'size_bytes' to numeric (if needed)
    df['iteration'] = pd.to_numeric(df['iteration'], errors='raise')
    df['duration_ns'] = pd.to_numeric(df['duration_ns'], errors='raise')
    df['size_bytes'] = pd.to_numeric(df['size_bytes'], errors='raise')

    # Calculate throughput (bytes per second)
    df['throughput'] = 1e9 * df['size_bytes'] / df['duration_ns']
    return df

def main(args):

  for file in args.csv_files:
    # Load CSV into DataFrame
    df = pd.read_csv(file)
    
    # Convert 'a' and 'b' to numeric (if needed)
    df['iteration'] = pd.to_numeric(df['iteration'], errors='raise')
    df['duration_ns'] = pd.to_numeric(df['duration_ns'], errors='raise')
    df['size_bytes'] = pd.to_numeric(df['size_bytes'], errors='raise')

    # Calculate throughput (bytes per second)
    df['throughput'] = 1e9 * df['size_bytes'] / df['duration_ns']
    
    # Plot
    plt.figure()
    plt.scatter(df['size_bytes'], df['throughput'])
    plt.xscale('log')  # Logarithmic scale for x-axis
    plt.yscale('log')  # Logarithmic scale for y-axis
    plt.xlabel('Size (bytes, log scale)')
    plt.ylabel('Throughput (bytes/sec, log scale)')
    plt.title(f'Scatter plot for {os.path.basename(file)}')
    plt.grid(True)
    plt.tight_layout()
    
    # Show or save
    plt.show()  # Or: plt.savefig(f"{file}_plot.png")


def parse_arguments():
  parser = ArgumentParser(description="Conversion Script eCAL HDF5 to MCap")
  parser.add_argument("csv_files", nargs='+', help="Paths to one or more CSV files")
  args = parser.parse_args()    

  return args

if __name__ == "__main__":
  args = parse_arguments()
  main(args)      