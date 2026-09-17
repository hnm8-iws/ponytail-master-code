import os
import io
import base64
import requests
from flask import Flask, render_template, request, jsonify, send_file

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/convert', methods=['POST'])
def convert():
    if 'pdfFile' not in request.files:
        return jsonify({'error': 'Không tìm thấy file PDF.'}), 400

    if 'apiKey' not in request.form or not request.form['apiKey']:
        return jsonify({'error': 'Vui lòng cung cấp ConvertAPI Secret Key.'}), 400

    file = request.files['pdfFile']
    api_key = request.form['apiKey']

    if file.filename == '':
        return jsonify({'error': 'File không hợp lệ.'}), 400

    if not file.filename.lower().endswith('.pdf'):
        return jsonify({'error': 'Vui lòng chọn một file PDF.'}), 400

    try:
        # Read file content
        file_content = file.read()

        # ConvertAPI endpoints: https://v2.convertapi.com/convert/pdf/to/docx
        url = f'https://v2.convertapi.com/convert/pdf/to/docx?Secret={api_key}'

        # Request payload setup
        files = {
            'File': (file.filename, file_content, 'application/pdf')
        }

        # Make request to ConvertAPI
        response = requests.post(url, files=files)

        if response.status_code != 200:
            error_data = response.json()
            error_msg = error_data.get('Message', 'Lỗi không xác định từ ConvertAPI.')
            return jsonify({'error': f'ConvertAPI Error: {error_msg}'}), response.status_code

        response_data = response.json()

        # ConvertAPI returns a list of files, we get the first one (the docx file)
        if 'Files' not in response_data or len(response_data['Files']) == 0:
            return jsonify({'error': 'Không nhận được file kết quả từ ConvertAPI.'}), 500

        result_file = response_data['Files'][0]
        file_data_base64 = result_file.get('FileData')

        if not file_data_base64:
             return jsonify({'error': 'File kết quả trả về không có dữ liệu (FileData trống).'}), 500

        # Decode base64 to binary
        docx_bytes = base64.b64decode(file_data_base64)

        # Create an in-memory file
        mem_file = io.BytesIO(docx_bytes)
        mem_file.seek(0)

        original_name = os.path.splitext(file.filename)[0]
        download_name = f"{original_name}.docx"

        return send_file(
            mem_file,
            as_attachment=True,
            download_name=download_name,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )

    except Exception as e:
        return jsonify({'error': f'Lỗi hệ thống: {str(e)}'}), 500

if __name__ == '__main__':
    # Run app, accessible from local network (Termux default is usually local only but 0.0.0.0 exposes it to LAN if needed)
    app.run(host='0.0.0.0', port=5000, debug=True)
