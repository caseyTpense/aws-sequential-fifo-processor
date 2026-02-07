# Sequential FIFO Queue Processing with Step Functions

## Overview

This CloudFormation template deploys a complete solution for processing SQS FIFO queue messages **sequentially** with **long-running (35-minute) durable execution** per message using AWS Step Functions.

## What Was Built

### Architecture Components

1. **SQS FIFO Queue** (`fifo-durable-test.fifo`)
   - Ensures messages are delivered in order
   - Content-based deduplication prevents duplicates
   - 36-minute visibility timeout (longer than processing time)

2. **DynamoDB Table** (`fifo-execution-tracker`)
   - Tracks the current running execution per message group
   - Enables sequential processing enforcement
   - Stores execution ARN, status, and start time

3. **Lambda Trigger Function** (`fifo-sfn-trigger`)
   - Receives messages from SQS (1 at a time)
   - Checks DynamoDB for previous execution
   - Waits for previous execution to complete
   - Starts new Step Functions execution
   - Updates DynamoDB with current execution

4. **Step Functions State Machine** (`fifo-durable-workflow`)
   - Invokes processor Lambda
   - Waits for 35 minutes (durable execution)
   - Completes successfully

5. **Lambda Processor Function** (`fifo-step-processor`)
   - Logs message details
   - Processes message content
   - Returns success

### Why This Architecture?

**Problem**: Need to process messages sequentially with long wait times (35 minutes) that exceed Lambda's 15-minute timeout.

**Solution**:
- **SQS FIFO Queue**: Guarantees message ordering
- **Lambda Concurrency = 1**: Ensures only one message processed at a time
- **DynamoDB Tracking**: Enforces sequential execution across Step Functions
- **Step Functions Wait**: Handles 35-minute durable wait (can go up to 1 year)
- **Sequential Logic**: Lambda waits for previous Step Functions execution to complete before starting next

**Key Benefits**:
- ✅ True sequential processing (no concurrent executions)
- ✅ Long-running workflows (35 minutes per message)
- ✅ No compute cost during wait time (Step Functions suspends)
- ✅ Automatic retry and error handling
- ✅ FIFO ordering guaranteed
- ✅ Scalable to any wait duration (up to 1 year)

## How It Works

### Message Flow

```
1. Message arrives in SQS FIFO Queue
   ↓
2. Lambda Trigger (concurrency=1) receives message
   ↓
3. Check DynamoDB: Is there a previous execution running?
   ├─ YES → Wait 10 seconds, check again (loop)
   └─ NO → Continue
   ↓
4. Start Step Functions execution
   ↓
5. Store execution info in DynamoDB
   ↓
6. Step Functions: Invoke Processor Lambda
   ↓
7. Step Functions: Wait 35 minutes (durable)
   ↓
8. Step Functions: Complete
   ↓
9. Next message starts (repeat from step 2)
```

### Sequential Processing Logic

**Key Mechanism**: The Lambda Trigger function enforces sequential processing by:

1. **Reading DynamoDB**: Gets the current running execution for the message group
2. **Polling Step Functions**: Checks if previous execution is still RUNNING
3. **Waiting**: If RUNNING, sleeps 10 seconds and checks again
4. **Starting**: Once previous execution completes (SUCCEEDED/FAILED), starts new execution
5. **Updating**: Stores new execution in DynamoDB

**Why This Works**:
- Lambda concurrency = 1 ensures only one Lambda instance processes messages
- DynamoDB acts as a shared state store across executions
- Step Functions handles the long wait without consuming compute resources
- FIFO queue ensures messages arrive in order

### Timing Example (3 messages)

```
Time    | Message 1      | Message 2      | Message 3
--------|----------------|----------------|----------------
00:00   | Start          | In Queue       | In Queue
00:01   | Processing     | Waiting        | In Queue
35:00   | Complete       | Start          | In Queue
35:01   | Done           | Processing     | Waiting
70:00   | Done           | Complete       | Start
70:01   | Done           | Done           | Processing
105:00  | Done           | Done           | Complete
```

## Deployment Instructions

### Prerequisites

- AWS CLI configured with appropriate credentials
- Permissions to create: Lambda, Step Functions, SQS, DynamoDB, IAM roles
- Choose a region (e.g., us-east-2)

### Option 1: AWS Console

1. **Open CloudFormation Console**
   ```
   https://console.aws.amazon.com/cloudformation
   ```

2. **Create Stack**
   - Click "Create stack" → "With new resources"
   - Choose "Upload a template file"
   - Upload `cloudformation-template.yaml`
   - Click "Next"

3. **Configure Stack**
   - Stack name: `fifo-sequential-processor`
   - Parameters:
     - WaitTimeMinutes: `35` (or customize)
   - Click "Next"

4. **Configure Options** (optional)
   - Add tags if desired
   - Click "Next"

5. **Review and Create**
   - Check "I acknowledge that AWS CloudFormation might create IAM resources"
   - Click "Create stack"

6. **Wait for Completion**
   - Status will change to `CREATE_COMPLETE` (~3-5 minutes)

### Option 2: AWS CLI

```bash
# Deploy the stack
aws cloudformation create-stack \
  --stack-name fifo-sequential-processor \
  --template-body file://cloudformation-template.yaml \
  --parameters ParameterKey=WaitTimeMinutes,ParameterValue=35 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-2

# Wait for completion
aws cloudformation wait stack-create-complete \
  --stack-name fifo-sequential-processor \
  --region us-east-2

# Get outputs
aws cloudformation describe-stacks \
  --stack-name fifo-sequential-processor \
  --region us-east-2 \
  --query 'Stacks[0].Outputs'
```

### Option 3: AWS CDK (if you prefer)

```bash
# Install CDK
npm install -g aws-cdk

# Bootstrap (first time only)
cdk bootstrap

# Deploy
cdk deploy
```

## Testing the Deployment

### 1. Send Test Messages

Create a test script `send_messages.py`:

```python
import boto3
import json
from datetime import datetime

sqs = boto3.client('sqs', region_name='us-east-2')

# Get queue URL from CloudFormation outputs
queue_url = 'YOUR_QUEUE_URL_FROM_OUTPUTS'

# Send 3 test messages
for i in range(1, 4):
    msg = {
        'id': i,
        'data': f'Test message {i}',
        'timestamp': datetime.now().isoformat()
    }
    
    response = sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps(msg),
        MessageGroupId='test-group',
    )
    
    print(f"Sent message {i}: {response['MessageId']}")
```

Run it:
```bash
python3 send_messages.py
```

### 2. Monitor Executions

**Check Step Functions Console**:
```
https://console.aws.amazon.com/states/home?region=us-east-2#/statemachines
```

**List executions via CLI**:
```bash
aws stepfunctions list-executions \
  --state-machine-arn YOUR_STATE_MACHINE_ARN \
  --region us-east-2
```

**Watch Lambda logs**:
```bash
aws logs tail /aws/lambda/fifo-sfn-trigger --follow --region us-east-2
```

### 3. Verify Sequential Processing

Expected behavior for 3 messages:
- Message 1: Starts immediately, runs 35 minutes
- Message 2: Starts after message 1 completes (~35 min wait)
- Message 3: Starts after message 2 completes (~70 min wait)

**Total time: ~105 minutes**

Check DynamoDB:
```bash
aws dynamodb scan \
  --table-name fifo-execution-tracker \
  --region us-east-2
```

## Customization

### Change Wait Time

Update the `WaitTimeMinutes` parameter when deploying:

```bash
aws cloudformation update-stack \
  --stack-name fifo-sequential-processor \
  --use-previous-template \
  --parameters ParameterKey=WaitTimeMinutes,ParameterValue=60 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-2
```

### Modify Processor Logic

Edit the `ProcessorFunction` code in the template to add your custom processing logic:

```python
def lambda_handler(event, context):
    # Your custom processing here
    # Example: Call external API, write to database, etc.
    
    record = event['Records'][0]
    body = json.loads(record['body'])
    
    # Process the message
    result = process_message(body)
    
    return {'statusCode': 200, 'result': result}
```

### Add Multiple Message Groups

Messages with different `MessageGroupId` values will be processed independently:

```python
# Group 1 - processes sequentially
sqs.send_message(QueueUrl=queue_url, MessageBody='...', MessageGroupId='group-1')

# Group 2 - processes sequentially (independent of group-1)
sqs.send_message(QueueUrl=queue_url, MessageBody='...', MessageGroupId='group-2')
```

## Cost Estimation

For 100 messages with 35-minute wait each:

- **Step Functions**: $0.025 per 1,000 state transitions × 300 transitions = $0.0075
- **Lambda Trigger**: $0.20 per 1M requests × 100 = $0.00002
- **Lambda Processor**: $0.20 per 1M requests × 100 = $0.00002
- **DynamoDB**: $1.25 per million writes × 100 = $0.000125
- **SQS**: $0.40 per million requests × 100 = $0.00004

**Total: ~$0.01 for 100 messages (~58 hours of processing)**

## Cleanup

### Delete Stack

**Console**:
1. Go to CloudFormation console
2. Select `fifo-sequential-processor` stack
3. Click "Delete"
4. Confirm deletion

**CLI**:
```bash
aws cloudformation delete-stack \
  --stack-name fifo-sequential-processor \
  --region us-east-2
```

This will automatically delete all resources created by the stack.

## Troubleshooting

### Messages Not Processing

1. **Check Lambda logs**:
   ```bash
   aws logs tail /aws/lambda/fifo-sfn-trigger --region us-east-2
   ```

2. **Check Step Functions executions**:
   ```bash
   aws stepfunctions list-executions \
     --state-machine-arn YOUR_ARN \
     --status-filter FAILED \
     --region us-east-2
   ```

3. **Check DynamoDB**:
   ```bash
   aws dynamodb scan --table-name fifo-execution-tracker --region us-east-2
   ```

### Executions Running Concurrently

- Verify Lambda concurrency is set to 1
- Check DynamoDB for tracking data
- Review trigger function logs for wait logic

### Long Wait Times Between Messages

- Normal: ~1 minute gap between executions (Lambda processing time)
- If longer: Check Lambda timeout settings and error logs

## Support

For issues or questions:
1. Check CloudWatch Logs for all Lambda functions
2. Review Step Functions execution history
3. Verify IAM permissions are correct
4. Ensure queue visibility timeout > wait time

## License

This template is provided as-is for educational and production use.
