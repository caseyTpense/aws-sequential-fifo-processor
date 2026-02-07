#!/usr/bin/env python3
"""
Test script to send messages to FIFO queue in us-east-2.
Sends 3 messages to test sequential processing with durable functions.
"""
import boto3
import json
from datetime import datetime

sqs = boto3.client('sqs', region_name='us-east-2')
queue_url = 'https://sqs.us-east-2.amazonaws.com/499011538627/fifo-durable-test-east2.fifo'

messages = [
    {'id': 1, 'data': 'First message - should process first'},
    {'id': 2, 'data': 'Second message - should wait 35 min'},
    {'id': 3, 'data': 'Third message - should wait 70 min'},
]

print(f"[{datetime.now()}] Sending {len(messages)} messages to FIFO queue (us-east-2)...")

for msg in messages:
    response = sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps(msg),
        MessageGroupId='test-group',  # Same group = sequential processing
    )
    print(f"[{datetime.now()}] Sent message {msg['id']}: {response['MessageId']}")

print(f"\n[{datetime.now()}] All messages sent!")
print("\nExpected behavior with Lambda Durable Functions:")
print("- Message 1 starts immediately, runs for 35 minutes (durable wait)")
print("- Message 2 starts after message 1 completes (35 min wait)")
print("- Message 3 starts after message 2 completes (70 min wait)")
print("\nMonitor with:")
print("  aws logs tail /aws/lambda/fifo-durable-test-east2 --follow --region us-east-2")
