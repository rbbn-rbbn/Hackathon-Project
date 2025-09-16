# log_parser.py
# This script reads a log file, parses it, and outputs a JSON object.

import re
import json
from datetime import datetime
from collections import defaultdict

def parse_log_line(line):
    # Adjusted regex to capture timestamp and handle 'A' for ASSERT
    # Updated to capture process_id, thread_id, span_id, and parent_span_id
    # Adjusted regex to capture timestamp, process info, trace_component, event_type,
    # message, and an optional call_id (0x...) at the end of the message.
    pattern = r'([\w\s\d:.]+)\s+(\w+)\[(\d+):(\d+):(\d+):(\d+)\]:\s*([\w:]+)\s*([<>AD])\s*(.*?)(?:\s*\[(0x[0-9a-fA-F]+)\])?'
    match = re.search(pattern, line)
    if match:
        try:
            timestamp = datetime.strptime(match.group(1), '%b %d %H:%M:%S.%f')
            timestamp_iso = timestamp.isoformat()
        except ValueError:
            timestamp_iso = "Invalid Timestamp"
            
        trace_component_full = match.group(7)
        event_type = get_event_type(match.group(8))
        raw_message_prefix = match.group(9).strip() # Message part before optional [0x...]
        call_id = match.group(10) # The 0x... identifier, if present

        function_name = None
        if event_type in ['ENTRY', 'EXIT']:
            # If a call_id is present, the function name is likely the raw_message_prefix
            if call_id:
                function_name = raw_message_prefix
            else:
                # Fallback if no call_id, take the first word
                function_name = raw_message_prefix.split(' ')[0]

        return {
            "timestamp": timestamp_iso,
            "process": match.group(2),
            "process_id": match.group(3),
            "thread_id": match.group(4),
            "thread_detail_id_1": match.group(5), # Renamed from span_id
            "thread_detail_id_2": match.group(6), # Renamed from parent_span_id
            "trace_component": trace_component_full,
            "event_type": event_type,
            "message": f"{trace_component_full} {raw_message_prefix}",
            "function_name": function_name,
            "call_id": call_id, # New field for the 0x... identifier
            "parent_call_id": None # Will be filled in parse_log_to_json
        }
    return None

def get_event_type(symbol):
    if symbol == '>': return 'ENTRY'
    if symbol == '<': return 'EXIT'
    if symbol == 'D': return 'DEBUG'
    if symbol == 'A': return 'ASSERT'
    return 'UNKNOWN'

def parse_log_to_json(log_file_path, output_file_path):
    events = []
    try:
        with open(log_file_path, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                if not line.strip(): continue
                parsed_data = parse_log_line(line)
                if parsed_data:
                    parsed_data['id'] = f'E{i}'
                    events.append(parsed_data)
    except FileNotFoundError:
        error_message = {"error": f"Log file not found at {log_file_path}"}
        with open(output_file_path, 'w', encoding='utf-8') as f:
            json.dump(error_message, f, indent=4)
        return

    # Sort events by timestamp for chronological processing
    events.sort(key=lambda e: e['timestamp'])

    call_stack_by_thread = defaultdict(list) # thread_id -> [call_id_stack]

    for event in events:
        thread_id = event['thread_id']
        call_id = event['call_id']
        event_type = event['event_type']

        if event_type == 'ENTRY':
            if call_id: # Only process if a valid call_id exists
                if call_stack_by_thread[thread_id]:
                    event['parent_call_id'] = call_stack_by_thread[thread_id][-1]
                call_stack_by_thread[thread_id].append(call_id)
        elif event_type == 'EXIT':
            if call_id: # Only process if a valid call_id exists
                if call_stack_by_thread[thread_id] and call_stack_by_thread[thread_id][-1] == call_id:
                    call_stack_by_thread[thread_id].pop()
                # else: # Handle unmatched EXIT or stack mismatch if necessary
                #     print(f"Warning: Unmatched EXIT for call_id {call_id} in thread {thread_id}")

    with open(output_file_path, 'w', encoding='utf-8') as f:
        json.dump(events, f, indent=4)

def main():
    log_file = 'C:\\Users\\mkalra\\Downloads\\Hackathon-Project-main\\Hackathon-Project-main\\log.txt'
    output_file = 'C:\\Users\\mkalra\\Downloads\\Hackathon-Project-main\\Hackathon-Project-main\\log_map.json'
    parse_log_to_json(log_file, output_file)
    print(f"Successfully parsed log file and saved JSON to {output_file}")

if __name__ == "__main__":
    main()
