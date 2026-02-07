#!/usr/bin/env python3
"""
Test script for deployed CloudFormation stack.
Sends messages and monitors sequential processing.
"""
import boto3
import json
import sys
from datetime import datetime
import time

def get_stack_outputs(stack_name, region):
    """Get CloudFormation stack outputs."""
    cfn = boto3.client('cloudformation', region_name=region)
    response = cfn.describe_stacks(StackName=stack_name)
    outputs = response['Stacks'][0]['Outputs']
    return {o['OutputKey']: o['OutputValue'] for o in outputs}

def send_messages(queue_url, num_messages, region):
    """Send test messages to queue."""
    sqs = boto3.client('sqs', region_name=region)
    
    print(f"Sending {num_messages} messages...")
    message_ids = []
    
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
        
        message_ids.append(response['MessageId'])
        print(f"  [{i}/{num_messages}] Sent: {response['MessageId'][:8]}...")
    
    return message_ids

def monitor_executions(state_machine_arn, region, expected_count):
    """Monitor Step Functions executions."""
    sfn = boto3.client('stepfunctions', region_name=region)
    
    print(f"\nMonitoring executions (checking every 30 seconds)...")
    print("=" * 80)
    
    while True:
        response = sfn.list_executions(
            stateMachineArn=state_machine_arn,
            maxResults=50
        )
        
        executions = response['executions']
        running = [e for e in executions if e['status'] == 'RUNNING']
        succeeded = [e for e in executions if e['status'] == 'SUCCEEDED']
        failed = [e for e in executions if e['status'] in ['FAILED', 'TIMED_OUT', 'ABORTED']]
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Status:")
        print(f"  Running: {len(running)}")
        print(f"  Succeeded: {len(succeeded)}")
        print(f"  Failed: {len(failed)}")
        
        if running:
            exec_name = running[0]['name']
            elapsed = (datetime.now(running[0]['startDate'].tzinfo) - running[0]['startDate']).total_seconds() / 60
            print(f"  Current: {exec_name} ({elapsed:.1f} min elapsed)")
        
        if len(succeeded) >= expected_count:
            print(f"\n✅ All {expected_count} executions completed successfully!")
            break
        
        if len(failed) > 0:
            print(f"\n⚠️  {len(failed)} execution(s) failed!")
            for e in failed:
                print(f"    {e['name']}: {e['status']}")
            break
        
        time.sleep(30)

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 test_deployment.py <stack-name> [num-messages] [region]")
        print("Example: python3 test_deployment.py fifo-sequential-processor 3 us-east-2")
        sys.exit(1)
    
    stack_name = sys.argv[1]
    num_messages = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    region = sys.argv[3] if len(sys.argv) > 3 else 'us-east-2'
    
    print(f"Testing CloudFormation stack: {stack_name}")
    print(f"Region: {region}")
    print(f"Messages: {num_messages}")
    print("=" * 80)
    
    # Get stack outputs
    print("\nRetrieving stack outputs...")
    outputs = get_stack_outputs(stack_name, region)
    
    queue_url = outputs['QueueUrl']
    state_machine_arn = outputs['StateMachineArn']
    
    print(f"  Queue URL: {queue_url}")
    print(f"  State Machine: {state_machine_arn}")
    
    # Send messages
    print(f"\n{'='*80}")
    message_ids = send_messages(queue_url, num_messages, region)
    
    print(f"\n✅ Sent {len(message_ids)} messages")
    print(f"Expected completion time: ~{num_messages * 35} minutes")
    
    # Monitor
    monitor_executions(state_machine_arn, region, num_messages)

if __name__ == '__main__':
    main()
