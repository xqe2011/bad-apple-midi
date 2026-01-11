#!/usr/bin/env python3
"""
Convert output.mid to audio.bin with format:
- uint8_t velocity (0-100, mapped from MIDI 0-127)
- uint16_t frequency (in Hz)
- uint16_t delay (in ms)
Idle periods are represented as velocity = 0
"""

import mido
import struct
import os

def midi_note_to_frequency(note):
    """
    Convert MIDI note number to frequency in Hz.
    Formula: frequency = 440 * 2^((note - 69) / 12)
    where 69 is MIDI note A4 (440 Hz)
    """
    return int(440 * (2 ** ((note - 69) / 12)))

def midi_velocity_to_0_100(velocity):
    """
    Map MIDI velocity (0-127) to 0-100.
    """
    return int((velocity * 100) / 127)

def tempo_to_bpm(tempo):
    """
    Convert tempo (microseconds per quarter note) to BPM.
    Formula: BPM = 60,000,000 / tempo
    """
    return 60000000 / tempo

def convert_midi_to_binary(midi_path, output_path):
    """
    Convert MIDI file to binary format.
    
    Args:
        midi_path: Path to input MIDI file
        output_path: Path to output binary file
    """
    print(f"Reading MIDI file: {midi_path}")
    mid = mido.MidiFile(midi_path)
    
    print(f"MIDI file info:")
    print(f"  - Ticks per beat: {mid.ticks_per_beat}")
    print(f"  - Type: {mid.type}")
    print(f"  - Tracks: {len(mid.tracks)}")
    
    # Get MIDI file length (mido calculates this)
    midi_length_sec = mid.length
    print(f"  - MIDI file length (mido): {midi_length_sec:.3f} seconds ({midi_length_sec * 1000:.1f} ms)")
    
    # Collect all events with absolute time in ticks
    # We'll convert to milliseconds later accounting for tempo changes
    all_events = []  # List of (time_ticks, type, note, velocity)
    tempo_events = []  # List of (time_ticks, tempo)
    
    # Default tempo: 500000 microseconds per quarter note (120 BPM)
    default_tempo = 500000
    
    # Process all tracks
    for track in mid.tracks:
        time_ticks = 0
        
        for msg in track:
            time_ticks += msg.time
            
            if msg.type == 'set_tempo':
                tempo_events.append((time_ticks, msg.tempo))
            elif msg.type == 'note_on':
                # note_on with velocity 0 is treated as note_off
                if msg.velocity == 0:
                    all_events.append((time_ticks, 'note_off', msg.note, 0))
                else:
                    all_events.append((time_ticks, 'note_on', msg.note, msg.velocity))
            elif msg.type == 'note_off':
                all_events.append((time_ticks, 'note_off', msg.note, 0))
    
    # Sort all events by time
    all_events.sort(key=lambda x: x[0])
    tempo_events.sort(key=lambda x: x[0])
    
    print(f"Found {len(all_events)} note events")
    if tempo_events:
        print(f"Found {len(tempo_events)} tempo changes:")
        for time_ticks, tempo in tempo_events:
            bpm = tempo_to_bpm(tempo)
            print(f"  - At {time_ticks} ticks: {bpm:.2f} BPM (tempo: {tempo} μs/quarter)")
    else:
        # Print default tempo
        default_bpm = tempo_to_bpm(default_tempo)
        print(f"Using default tempo: {default_bpm:.2f} BPM")
    
    # Convert ticks to milliseconds, accounting for tempo changes
    # Build tempo timeline
    tempo_timeline = [(0, default_tempo)]
    for time_ticks, tempo in tempo_events:
        tempo_timeline.append((time_ticks, tempo))
    
    def ticks_to_ms(ticks):
        """Convert ticks to milliseconds using tempo timeline."""
        total_ms = 0
        prev_ticks = 0
        prev_tempo = default_tempo
        
        # Accumulate time across all tempo segments up to the target ticks
        for seg_time, seg_tempo in tempo_timeline:
            if seg_time > ticks:
                # This segment is beyond our target, use previous tempo
                break
            
            # Add time for the segment from prev_ticks to seg_time
            if seg_time > prev_ticks:
                beats = (seg_time - prev_ticks) / mid.ticks_per_beat
                microseconds = beats * prev_tempo
                total_ms += round(microseconds / 1000)
            
            prev_ticks = seg_time
            prev_tempo = seg_tempo
        
        # Add remaining time from last segment to target ticks
        if ticks > prev_ticks:
            beats = (ticks - prev_ticks) / mid.ticks_per_beat
            microseconds = beats * prev_tempo
            total_ms += round(microseconds / 1000)
        
        return total_ms
    
    # Convert all events to milliseconds
    events_ms = []
    for time_ticks, event_type, note, velocity in all_events:
        time_ms = ticks_to_ms(time_ticks)
        events_ms.append((time_ms, event_type, note, velocity))
    
    # Calculate original MIDI duration (from last event)
    original_duration_ms = 0
    if events_ms:
        original_duration_ms = events_ms[-1][0]  # Time of last event
    
    # Also use mido's calculated length for comparison
    midi_length_ms = midi_length_sec * 1000
    
    # Process events to create binary output
    binary_data = []
    last_time_ms = 0
    current_notes = {}  # Track active notes: {note: velocity}
    
    for time_ms, event_type, note, velocity in events_ms:
        delay_ms = time_ms - last_time_ms
        
        # Output state for the delay period
        if delay_ms > 0:
            if current_notes:
                # Output the first active note (lowest note number)
                active_note = min(current_notes.keys())
                active_velocity = current_notes[active_note]
                frequency = midi_note_to_frequency(active_note)
                velocity_mapped = midi_velocity_to_0_100(active_velocity)
                
                binary_data.append({
                    'velocity': velocity_mapped,
                    'frequency': frequency,
                    'delay': delay_ms
                })
            else:
                # Idle period - velocity = 0
                binary_data.append({
                    'velocity': 0,
                    'frequency': 0,  # Frequency doesn't matter when velocity is 0
                    'delay': delay_ms
                })
        
        # Update current notes based on event
        if event_type == 'note_on':
            current_notes[note] = velocity
        elif event_type == 'note_off':
            if note in current_notes:
                del current_notes[note]
        
        last_time_ms = time_ms
    
    # Write binary file
    print(f"Writing binary data to {output_path}...")
    with open(output_path, 'wb') as f:
        for entry in binary_data:
            # Pack: uint8_t velocity, uint16_t frequency, uint16_t delay
            f.write(struct.pack('<BHH', entry['velocity'], entry['frequency'], entry['delay']))
    
    print(f"Conversion complete!")
    print(f"  - Output binary: {output_path}")
    print(f"  - Total entries: {len(binary_data)}")
    print(f"  - Total size: {len(binary_data) * 5} bytes (5 bytes per entry)")
    
    # Print some statistics
    active_notes = sum(1 for e in binary_data if e['velocity'] > 0)
    idle_periods = sum(1 for e in binary_data if e['velocity'] == 0)
    print(f"  - Active notes: {active_notes}")
    print(f"  - Idle periods: {idle_periods}")
    
    # Calculate and compare timing
    converted_duration_ms = sum(e['delay'] for e in binary_data)
    original_duration_sec = original_duration_ms / 1000.0
    converted_duration_sec = converted_duration_ms / 1000.0
    difference_ms = converted_duration_ms - original_duration_ms
    difference_sec = difference_ms / 1000.0
    difference_percent = (difference_ms / original_duration_ms * 100) if original_duration_ms > 0 else 0
    
    print(f"\nTiming comparison:")
    print(f"  - Original MIDI duration (from events): {original_duration_ms} ms ({original_duration_sec:.3f} seconds)")
    print(f"  - Original MIDI duration (mido.length): {midi_length_ms:.1f} ms ({midi_length_sec:.3f} seconds)")
    print(f"  - Converted audio duration: {converted_duration_ms} ms ({converted_duration_sec:.3f} seconds)")
    print(f"  - Difference (vs events): {difference_ms:+d} ms ({difference_sec:+.3f} seconds, {difference_percent:+.2f}%)")
    
    # Compare with mido's length
    difference_mido_ms = converted_duration_ms - midi_length_ms
    difference_mido_sec = difference_mido_ms / 1000.0
    difference_mido_percent = (difference_mido_ms / midi_length_ms * 100) if midi_length_ms > 0 else 0
    print(f"  - Difference (vs mido.length): {difference_mido_ms:+.1f} ms ({difference_mido_sec:+.3f} seconds, {difference_mido_percent:+.2f}%)")
    
    if abs(difference_percent) < 0.1:
        print(f"  ✓ Timing matches closely!")
    elif difference_ms > 0:
        print(f"  ⚠ Converted audio is SLOWER than original")
    else:
        print(f"  ⚠ Converted audio is FASTER than original")

if __name__ == "__main__":
    input_file = "input.mid"
    output_file = "audio.bin"
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found!")
        exit(1)
    
    convert_midi_to_binary(input_file, output_file)
