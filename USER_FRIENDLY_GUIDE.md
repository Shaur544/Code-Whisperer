# User-Friendly Code Explanations Guide

## 🎯 Overview

The Code Whisperer API now supports **user-friendly explanations** designed for non-technical users. You can get code explanations in three different styles:

- **Beginner**: Simple language, no technical jargon, analogies
- **Intermediate**: Clear explanations with some technical terms
- **Advanced**: Detailed technical analysis

## 🚀 How to Use

### 1. Start the Server
```bash
python start_server.py
```

### 2. Use the User-Friendly Endpoint

#### For Complete Beginners (No Programming Experience)
```bash
curl -X POST "http://localhost:8000/explain-repo-friendly" \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/your-repo",
    "explanation_style": "beginner"
  }'
```

#### For Learning Programmers
```bash
curl -X POST "http://localhost:8000/explain-repo-friendly" \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/your-repo",
    "explanation_style": "intermediate"
  }'
```

#### For Technical Users
```bash
curl -X POST "http://localhost:8000/explain-repo-friendly" \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/your-repo",
    "explanation_style": "advanced"
  }'
```

## 📚 Explanation Styles

### 🔰 Beginner Style
- **Perfect for**: Non-technical users, students, managers
- **Language**: Simple, everyday words
- **Features**: 
  - Real-world analogies
  - No technical jargon
  - Explains like you're 10 years old
  - Focus on "what" and "why"

**Example**: "This code is like a recipe that tells the computer how to make a shopping list. It looks at what you need, checks what you already have, and writes down only the things you need to buy."

### 📖 Intermediate Style
- **Perfect for**: Learning programmers, bootcamp students
- **Language**: Clear with some technical terms
- **Features**:
  - Step-by-step explanations
  - Programming concepts explained
  - Key parts highlighted
  - Focus on "how" it works

**Example**: "This function creates an array of items, loops through a database of inventory, and filters out items that are already in stock. It returns a new array with only the items that need to be purchased."

### 🎓 Advanced Style
- **Perfect for**: Experienced developers, code reviewers
- **Language**: Technical and comprehensive
- **Features**:
  - Technical implementation details
  - Design patterns and best practices
  - Performance considerations
  - Code quality analysis

**Example**: "This function implements a filter pattern using higher-order functions. It queries a database with optimized SELECT statements, applies functional programming principles for immutability, and returns a data structure optimized for subsequent operations."

## 🧪 Testing

### Test All Styles
```bash
python test_friendly_explanations.py
```

### Test with cURL
```bash
./test_curl.sh
```

### Test Specific Repository
```bash
python test_friendly_explanations.py
```

## 🎨 Use Cases

### For Product Managers
- Use **beginner** style to understand what your development team is building
- Get high-level explanations of features and functionality
- Understand the purpose and business value of code

### For Students
- Use **intermediate** style to learn programming concepts
- Understand code structure and flow
- Learn best practices and patterns

### For Code Reviews
- Use **advanced** style for detailed technical analysis
- Identify potential improvements and concerns
- Understand complex algorithms and patterns

## 🔧 API Endpoints

### Standard Endpoint (Technical)
```
POST /explain-repo
```

### User-Friendly Endpoint
```
POST /explain-repo-friendly
```

### Health Check
```
GET /health
```

## 📊 Response Format

All endpoints return the same response structure:

```json
{
  "status": "success",
  "repo_url": "https://github.com/user/repo",
  "files_processed": 10,
  "tech_stack": ["javascript", "react"],
  "explanations": [
    {
      "filename": "src/App.js",
      "type": "chunk",
      "explanation": "User-friendly explanation here..."
    }
  ],
  "processing_time": 25.3,
  "clone_time": 5.2,
  "ai_model_load_time": null,
  "repo_info": {
    "branch": "main",
    "commit": "abc123",
    "size_mb": 2.5
  }
}
```

## 🌟 Best Practices

1. **Choose the Right Style**:
   - Beginner: For understanding business logic
   - Intermediate: For learning and education
   - Advanced: For technical review and analysis

2. **Start Simple**: Begin with beginner explanations and gradually move to more technical ones

3. **Use for Learning**: Great for onboarding new team members

4. **Documentation**: Use explanations to create user-friendly documentation

## 🤝 Contributing

The explanation prompts can be customized in `server.py` in the `generate_friendly_prompt()` function. You can:

- Add new explanation styles
- Modify existing prompts
- Add domain-specific explanations
- Customize for different audiences
