#!/usr/bin/env python3
"""
Monitor sequential execution progress.
"""
import boto3
import json
from datetime import datetime
import time

sfn = boto3.client('stepfunctions', region_name='us-east-2')
dynamodb = boto3.resource('dynamodb', region_name='us-east-2')
table = dynamodb.Table('fifo-execution-tracker')

state_machine_arn = 'arn:aws:states:us-east-2:499011538627:stateMachine:fifo-durable-workflow'

def get_executions():
    """Get recent executions."""
    response = sfn.list_executions(
        stateMachineArn=state_machine_arn,
        maxResults=20
    )
    return response['executions']

def get_current_execution():
    """Get current execution from DynamoDB."""
    try:
        response = table.get_item(Key={'messageGroupId': 'test-group'})
        return response.get('Item')
    except:
        return None

def main():
    print(f"[{datetime.now()}] Monitoring sequential execution...")
    print("=" * 80)
    
    while True:
        executions = get_executions()
        current = get_current_execution()
        
        # Filter today's executions
        today_execs = [e for e in executions if e['startDate'].date() == datetime.now().date()]
        
        running = [e for e in today_execs if e['status'] == 'RUNNING']
        succeeded = [e for e in today_execs if e['status'] == 'SUCCEEDED']
        failed = [e for e in today_execs if e['status'] in ['FAILED', 'TIMED_OUT', 'ABORTED']]
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Status:")
        print(f"  Running: {len(running)}")
        print(f"  Succeeded: {len(succeeded)}")
        print(f"  Failed: {len(failed)}")
        print(f"  Total: {len(today_execs)}")
        
        if current:
            print(f"\n  Current execution: {current['executionName']}")
            print(f"  Started: {current['startTime']}")
        
        if running:
            print(f"\n  Active execution:")
            for e in running[:1]:
                elapsed = (datetime.now(e['startDate'].tzinfo) - e['startDate']).total_seconds() / 60
                print(f"    {e['name']}: {elapsed:.1f} min elapsed")
        
        if len(today_execs) > 0 and len(running) == 0 and len(failed) == 0:
            print("\n✅ All executions completed successfully!")
            break
        
        time.sleep(30)  # Check every 30 seconds

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped.")
