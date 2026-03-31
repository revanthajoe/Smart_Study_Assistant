import json

def modify_notebook(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        nb = json.load(f)

    for cell in nb['cells']:
        # Update markdown
        if cell['cell_type'] == 'markdown':
            cell['source'] = [s.replace('Llama 3.2 3B', 'TinyLlama 1.1B') for s in cell['source']]
            cell['source'] = [s.replace('Mistral 7B', 'TinyLlama 1.1B') for s in cell['source']]
        
        # Update code
        if cell['cell_type'] == 'code':
            source = ''.join(cell['source'])
            if 'meta-llama/Llama-3.2-3B-Instruct' in source or 'mistralai/Mistral-7B-Instruct-v0.1' in source or 'Llama 3.2 3B' in source or 'Mistral 7B' in source:
                source = source.replace('Llama 3.2 3B', 'TinyLlama 1.1B')
                source = source.replace('Mistral 7B', 'TinyLlama 1.1B')
                source = source.replace('meta-llama/Llama-3.2-3B-Instruct', 'TinyLlama/TinyLlama-1.1B-Chat-v1.0')
                source = source.replace('mistralai/Mistral-7B-Instruct-v0.1', 'TinyLlama/TinyLlama-1.1B-Chat-v1.0')
                source = source.replace('max_new_tokens=1024', 'max_new_tokens=512')
                # Split back into list of lines
                cell['source'] = [line + '\n' if not line.endswith('\n') else line for line in source.splitlines()]
                if cell['source'] and not source.endswith('\n'):
                    cell['source'][-1] = cell['source'][-1].rstrip('\n')
            
            # Update print statements or other text in code
            cell['source'] = [s.replace('Llama 3.2 3B', 'TinyLlama 1.1B') for s in cell['source']]
            cell['source'] = [s.replace('Mistral 7B', 'TinyLlama 1.1B') for s in cell['source']]

    # Clear outputs for the model loading cell to avoid confusion
    for cell in nb['cells']:
        if cell['cell_type'] == 'code' and 'TinyLlama' in ''.join(cell['source']):
            cell['outputs'] = []
            cell['execution_count'] = None

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(nb, f, indent=1)

if __name__ == "__main__":
    modify_notebook('r:/Personal/Projects/RAG/IntelliLearn-Smart_Study_Assistant/MLModels/final1 copy.ipynb')
