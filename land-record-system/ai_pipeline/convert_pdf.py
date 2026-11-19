import fitz  # PyMuPDF
import os

# Step back out of ai_pipeline/ to reach root storage/
pdf_path = "../storage/pdfs/26015.pdf"  
doc = fitz.open(pdf_path)

# Grab the first page
page = doc[0]
pix = page.get_pixmap(dpi=300)  # 300 DPI for high-resolution text clarity

# Save it as an image scan in root storage/scans/
output_image_path = "../storage/scans/26015.jpg"
pix.save(output_image_path)

print(f"Successfully converted PDF page to image at: {output_image_path}")