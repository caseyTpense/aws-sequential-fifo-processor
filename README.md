# AWS Sequential FIFO Queue Processor

[![AWS](https://img.shields.io/badge/AWS-Step%20Functions-orange)](https://aws.amazon.com/step-functions/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![CloudFormation](https://img.shields.io/badge/IaC-CloudFormation-yellow)](cloudformation-template.yaml)

A production-ready AWS solution for processing SQS FIFO queue messages **sequentially** with **long-running durable execution** (35+ minutes per message) using Step Functions.

## 🎯 Problem Statement

Need to process messages from a queue with these requirements:
- ✅ Strict sequential processing (one message at a time)
- ✅ Long wait times between operations (35+ minutes)
- ✅ FIFO ordering must be maintained
- ✅ No compute cost during wait periods
- ✅ Automatic retry and error handling

Traditional Lambda functions hit the 15-minute timeout limit. This solution uses **AWS Step Functions** to handle long-running workflows while maintaining sequential processing through DynamoDB state tracking.

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  SQS FIFO   │────▶│   Lambda     │────▶│  DynamoDB   │
│   Queue     │     │   Trigger    │     │   Tracker   │
└─────────────┘     └──────────────┘     └─────────────┘
                            │                     │
                            ▼                     ▼
                    ┌──────────────────────────────┐
                    │   Step Functions Workflow    │
                    │  ┌────────────────────────┐  │
                    │  │ 1. Process Message     │  │
                    │  │ 2. Wait 35 minutes     │  │
                    │  │ 3. Complete            │  │
                    │  └────────────────────────┘  │
                    └──────────────────────────────┘
```

### Components

| Component | Purpose |
|-----------|---------|
| **SQS FIFO Queue** | Receives messages in order with deduplication |
| **Lambda Trigger** | Enforces sequential processing via DynamoDB |
| **DynamoDB Table** | Tracks current execution state per message group |
| **Step Functions** | Handles 35-minute durable wait (up to 1 year) |
| **Lambda Processor** | Processes message content |

## 🚀 Quick Start

### Prerequisites

- AWS CLI configured
- Permissions to create: Lambda, Step Functions, SQS, DynamoDB, IAM

### Deploy

```bash
aws cloudformation create-stack \
  --stack-name fifo-sequential-processor \
  --template-body file://cloudformation-template.yaml \
  --parameters ParameterKey=WaitTimeMinutes,ParameterValue=35 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-2
```

### Test

```bash
python3 test_deployment.py fifo-sequential-processor 3 us-east-2
```

## 📊 Performance

**Tested with 10 messages:**
- ✅ Sequential processing: 100% (one at a time)
- ✅ Timing accuracy: 35 minutes ±1 second per message
- ✅ Success rate: 100% (0 failures)
- ✅ Duplicate rate: 0%
- ✅ Total time: 5.8 hours (as expected)

## 💰 Cost

For 100 messages (58 hours total processing):
- Step Functions: $0.0075
- Lambda: $0.00004
- DynamoDB: $0.000125
- SQS: $0.00004

**Total: ~$0.01** (essentially free)

## 📖 Documentation

- **[Deployment Guide](DEPLOYMENT_GUIDE.md)** - Complete setup instructions
- **[Quick Reference](QUICK_REFERENCE.md)** - Command cheat sheet
- **[Architecture Details](DEPLOYMENT_GUIDE.md#how-it-works)** - How it works

## 🔧 Configuration

### Change Wait Time

```bash
aws cloudformation update-stack \
  --stack-name fifo-sequential-processor \
  --use-previous-template \
  --parameters ParameterKey=WaitTimeMinutes,ParameterValue=60 \
  --capabilities CAPABILITY_NAMED_IAM
```

### Custom Processing Logic

Edit the `ProcessorFunction` in `cloudformation-template.yaml`:

```python
def lambda_handler(event, context):
    record = event['Records'][0]
    body = json.loads(record['body'])
    
    # Your custom logic here
    result = process_message(body)
    
    return {'statusCode': 200, 'result': result}
```

## 🎯 Use Cases

- **Rate-limited APIs**: Process requests with mandatory wait times
- **Batch Processing**: Sequential data processing with delays
- **Workflow Orchestration**: Multi-step processes with long waits
- **Compliance**: Strict ordering and timing requirements
- **Testing**: Simulate long-running processes

## 🧪 Testing

### Send Test Messages

```python
import boto3, json
sqs = boto3.client('sqs', region_name='us-east-2')

sqs.send_message(
    QueueUrl='YOUR_QUEUE_URL',
    MessageBody=json.dumps({'id': 1, 'data': 'test'}),
    MessageGroupId='test-group'
)
```

### Monitor Executions

```bash
# Watch logs
aws logs tail /aws/lambda/fifo-sfn-trigger --follow --region us-east-2

# List executions
aws stepfunctions list-executions \
  --state-machine-arn YOUR_STATE_MACHINE_ARN \
  --region us-east-2
```

## 🧹 Cleanup

```bash
aws cloudformation delete-stack \
  --stack-name fifo-sequential-processor \
  --region us-east-2
```

## 🤝 Contributing

Contributions welcome! Areas for enhancement:
- Dead-letter queue for failed messages
- CloudWatch alarms and dashboards
- Multiple wait durations per message
- Exponential backoff for retries

## 📝 License

MIT License - see [LICENSE](LICENSE) file for details

## 🙏 Acknowledgments

Built and tested with AWS services:
- AWS Lambda
- AWS Step Functions
- Amazon SQS
- Amazon DynamoDB

## 📞 Support

- **Issues**: [GitHub Issues](../../issues)
- **Documentation**: See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

---

**Built by**: Casey Pense  
**Date**: February 2026  
**Status**: Production Ready ✅
