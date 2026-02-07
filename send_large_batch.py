#!/usr/bin/env python3
"""
Send a larger batch of messages to test sequential processing.
"""
import boto3
import json
from datetime import datetime
import sys

sqs = boto3.client('sqs', region_name='us-east-2')
queue_url = 'https://sqs.us-east-2.amazonaws.com/499011538627/fifo-durable-test-east2.fifo'

# Get number of messages from command line, default to 10
num_messages = int(sys.argv[1]) if len(sys.argv) > 1 else 10

print(f"[{datetime.now()}] Sending {num_messages} messages to FIFO queue (us-east-2)...")
print(f"Expected total time: ~{num_messages * 35} minutes ({num_messages * 35 / 60:.1f} hours)")
print()

for i in range(1, num_messages + 1):
    msg = {
        'id': i,
        'data': f'Test message {i} of {num_messages}',
        'timestamp': datetime.now().isoformat()
    }
    
    response = sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps(msg),
        MessageGroupId='test-group',
    )
    
    print(f"[{datetime.now()}] Sent message {i}/{num_messages}: {response['MessageId']}")

print(f"\n[{datetime.now()}] All {num_messages} messages sent!")
print("\nExpected behavior:")
for i in range(1, num_messages + 1):
    start_min = (i - 1) * 35
    end_min = i * 35
    print(f"  Message {i}: Starts at ~{start_min} min, completes at ~{end_min} min")

print("\nMonitor with:")
print("  aws logs tail /aws/lambda/fifo-sfn-trigger --follow --region us-east-2")
print("\nCheck executions:")
print("  aws stepfunctions list-executions --state-machine-arn arn:aws:states:us-east-2:499011538627:stateMachine:fifo-durable-workflow --region us-east-2")
