#!/usr/bin/env python3
"""
Convert input.mp4 to 64x48 binary bitmap at 10fps.
Outputs both output.mp4 (video) and output.bin (binary data).
"""

import cv2
import numpy as np
import os

def convert_to_binary_bitmap(input_path, output_video_path, output_bin_path, target_fps=10):
    """
    Convert video to 64x48 binary bitmap at specified fps.
    
    Args:
        input_path: Path to input video file
        output_video_path: Path to output video file
        output_bin_path: Path to output binary data file
        target_fps: Target frames per second (default: 10)
    """
    # Open input video
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise ValueError(f"Error: Could not open video file {input_path}")
    
    # Get video properties
    original_fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    print(f"Input video: {width}x{height} @ {original_fps:.2f} fps, {total_frames} frames")
    
    # Calculate frame skip to achieve target fps
    frame_skip = max(1, int(original_fps / target_fps))
    actual_fps = original_fps / frame_skip
    print(f"Downsampling: skipping {frame_skip-1} frames between each frame")
    print(f"Target FPS: {target_fps}, Actual FPS: {actual_fps:.2f}")
    
    # Video writer setup
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out_video = cv2.VideoWriter(output_video_path, fourcc, actual_fps, (64, 48), isColor=False)
    
    # Binary output file
    binary_data = []
    
    # LVGL header: 0x00, 0x00, 0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF
    lvgl_header = bytes([0x00, 0x00, 0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF])
    
    frame_count = 0
    processed_count = 0
    
    print("Processing frames...")
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Only process every Nth frame (downsampling)
        if frame_count % frame_skip == 0:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Resize to 64x48
            resized = cv2.resize(gray, (64, 48), interpolation=cv2.INTER_AREA)
            
            # Convert to binary (threshold at 128)
            _, binary = cv2.threshold(resized, 128, 255, cv2.THRESH_BINARY)
            
            # Write to output video
            out_video.write(binary)
            
            # Convert to binary array (0 or 1)
            binary_array = (binary > 128).astype(np.uint8)
            
            # Pack bits: 64*48 = 3072 bits = 384 bytes per frame
            # Flatten the array and pack 8 bits into each byte
            flat = binary_array.flatten()
            packed = np.packbits(flat)
            
            # Prepend LVGL header to frame data
            frame_with_header = lvgl_header + packed.tobytes()
            binary_data.append(frame_with_header)
            
            processed_count += 1
            if processed_count % 100 == 0:
                print(f"Processed {processed_count} frames...")
        
        frame_count += 1
    
    # Release resources
    cap.release()
    out_video.release()
    
    # Write binary data to file
    print(f"Writing binary data to {output_bin_path}...")
    with open(output_bin_path, 'wb') as f:
        for frame_data in binary_data:
            f.write(frame_data)
    
    print(f"Conversion complete!")
    print(f"  - Output video: {output_video_path} ({processed_count} frames @ {actual_fps:.2f} fps)")
    if binary_data:
        print(f"  - Output binary: {output_bin_path} ({processed_count} frames, {len(binary_data[0])} bytes per frame)")
        print(f"  - Total binary size: {len(binary_data) * len(binary_data[0])} bytes")

if __name__ == "__main__":
    input_file = "input.mp4"
    output_video = "processed.mp4"
    output_bin = "video.bin"
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found!")
        exit(1)
    
    convert_to_binary_bitmap(input_file, output_video, output_bin, target_fps=10)
