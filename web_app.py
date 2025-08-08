from flask import Flask, render_template, request, redirect, send_file, url_for, flash
from werkzeug.utils import secure_filename
from lxml import etree
from markupsafe import Markup
import os

from fixer.rule_engine import apply_rules
from fixer.error_parser import parse_corefiling_errors

app = Flask(__name__)
app.secret_key = "your_secret_key"  # Needed for flashing messages
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


@app.route("/", methods=["GET", "POST"])
def index():
    fixed_xml = ""
    message = ""
    if request.method == "POST":
        xml_file = request.files.get("xmlfile")
        errors = request.form.get("errors")

        if not xml_file or not errors.strip():
            message = "Please upload an XML file and paste the validation errors."
            return render_template("index.html", fixed_xml="", message=message)

        filename = secure_filename(xml_file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        xml_file.save(filepath)

        try:
            parser = etree.XMLParser(recover=True)
            tree = etree.parse(filepath, parser)
            root = tree.getroot()
            parsed_errors = parse_corefiling_errors(errors)
            updated = apply_rules(tree, root, parsed_errors)

            fixed_xml = etree.tostring(root, pretty_print=True, encoding='unicode')
            message = "XML fixed successfully!" if updated else "No changes were needed."

            # Save rectified XML for viewing later
            output_path = os.path.join("corrected_output", "fixed.xml")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(fixed_xml)

        except Exception as e:
            message = f" Error: {str(e)}"

    return render_template("index.html", fixed_xml=fixed_xml, message=message)


@app.route('/fixed')
def view_corrected_xml():
    fixed_path = 'corrected_output/fixed.xml'
    try:
        with open(fixed_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return render_template('view_xml.html', content=Markup.escape(content))
    except FileNotFoundError:
        flash('Rectified XML not found. Please upload and fix an XML file first.')
        return redirect(url_for('index'))


if __name__ == "__main__":
    app.run(debug=True)
