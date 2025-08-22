import os
import torch
from sameo import SamEO  
import numpy as np

def main():
    print("====================================")
    print(" SAM Diagnostic Test - Model & GPU ")
    print("====================================\n")

    # 1. GPU Check
    print("1. Checking GPU availability...")
    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"Using device: {torch.cuda.get_device_name(0)}")
    else:
        print("⚠️ No GPU detected. The model may run slowly on CPU.")

    # 2. Load SAM model - USING SAMEO LIKE YOUR MAIN SCRIPT
    print("\n2. Loading SAM model...")
    try:
        # Use the same parameters as in your 3_sam_inference.py script
        sam_eo = SamEO(
            checkpoint="sam_vit_h_4b8939.pth",
            model_type='vit_h',
            device='cuda:0' if torch.cuda.is_available() else 'cpu',
            erosion_kernel=(3, 3),
            mask_multiplier=255,
        )
        print("✅ SAM model (vit_h) loaded successfully with SamEO!")
    except Exception as e:
        print(f"❌ ERROR loading SAM model: {e}")
        return

    # 3. Create dummy image 
    print("\n3. Creating dummy test image...")
    dummy_image = np.random.randint(0, 255, (512, 512, 3), dtype=np.uint8)
    print(f"Dummy image shape: {dummy_image.shape}, dtype: {dummy_image.dtype}")

    # 4. Run test prediction - USING SAMEO'S PREDICTION METHOD
    print("\n4. Running prediction on dummy image...")
    try:
        # Use the same prediction call as in your main script
        prediction = sam_eo(dummy_image)  # <-- CORRECTED PREDICTION CALL
        print("✅ SUCCESS! Prediction completed.")
        print(f"Prediction shape: {prediction.shape}")
        print(f"Prediction dtype: {prediction.dtype}")
        print(f"Prediction range: [{prediction.min()}, {prediction.max()}]")
    except Exception as e:
        print(f"❌ ERROR during prediction: {e}")
        import traceback
        traceback.print_exc()

    print("\n====================================")
    print(" Test Completed ")
    print("====================================")

if __name__ == "__main__":
    main()