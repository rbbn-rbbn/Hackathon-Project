# generate_diagram.py
import json
from collections import defaultdict

def get_event_style(event_type):
    if event_type == 'ENTRY': return 'entry'
    if event_type == 'EXIT': return 'exit'
    if event_type == 'DEBUG': return 'debug'
    if event_type == 'ASSERT': return 'assert'
    return ''

def generate_diagram_from_json(json_file_path, output_diagram_path):
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            events = json.load(f)
    except FileNotFoundError:
        print(f"Error: {json_file_path} not found.")
        return

    if not events:
        mermaid_string = "sequenceDiagram\n    autonumber\n    Note over A: No events found in log"
        with open(output_diagram_path, 'w', encoding='utf-8') as f:
            f.write(mermaid_string)
        return

    mermaid_string = "sequenceDiagram\n    autonumber\n"

    # Collect all unique trace_components to define participants
    participants = sorted(list(set(event['trace_component'] for event in events)))
    for participant in participants:
        # Sanitize participant name for Mermaid
        sanitized_participant = participant.replace('::', '_').replace('.', '_').replace('-', '_')
        mermaid_string += f"    participant {sanitized_participant} as {participant}\n"
    mermaid_string += "\n"

    # Create a map from span_id to event for quick lookup
    span_id_to_event = {event['span_id']: event for event in events}

    # Sort events by timestamp for chronological order in the diagram
    events.sort(key=lambda e: e['timestamp'])

    # Track active calls for ENTRY/EXIT pairs
    active_calls = defaultdict(list) # participant -> [function_name]

    for event in events:
        sender_component = event['trace_component'].replace('::', '_').replace('.', '_').replace('-', '_')
        message = event['message'].replace('"', '"').replace('\n', ' ').strip() # Sanitize message
        function_name = event['function_name']
        span_id = event['span_id']
        parent_span_id = event['parent_span_id']

        # Determine the actual sender and receiver for the message
        actual_sender = sender_component
        actual_receiver = sender_component

        if parent_span_id != '0' and parent_span_id in span_id_to_event:
            parent_event = span_id_to_event[parent_span_id]
            parent_component = parent_event['trace_component'].replace('::', '_').replace('.', '_').replace('-', '_')
            actual_sender = parent_component
            actual_receiver = sender_component

        if event['event_type'] == 'ENTRY':
            mermaid_string += f"    Note over {sender_component}: ENTRY: {function_name}\n"
            active_calls[sender_component].append(function_name)
            mermaid_string += f"    activate {sender_component}\n"
            if actual_sender != actual_receiver:
                mermaid_string += f"    {actual_sender} ->> {actual_receiver}: {message}\n"
            
        elif event['event_type'] == 'EXIT':
            if active_calls[sender_component] and active_calls[sender_component][-1] == function_name:
                active_calls[sender_component].pop()
                if actual_sender != actual_receiver:
                    mermaid_string += f"    {actual_receiver} -->> {actual_sender}: {message}\n"
            else:
                mermaid_string += f"    Note over {sender_component}: {message} (Unmatched EXIT)\n"
            mermaid_string += f"    deactivate {sender_component}\n"
        elif event['event_type'] == 'ASSERT':
            mermaid_string += f"    Note over {sender_component}: ASSERT: {message}\n"
        elif event['event_type'] == 'DEBUG':
            mermaid_string += f"    Note over {sender_component}: DEBUG: {message}\n"
        else:
            mermaid_string += f"    Note over {sender_component}: {message}\n"

    with open(output_diagram_path, 'w', encoding='utf-8') as f:
        f.write(mermaid_string)
