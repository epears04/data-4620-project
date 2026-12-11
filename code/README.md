## Data 4620 Final Project

Members: Ashley Navos, Ellie Pearson, Julia Lu, Nick Carboni

The notebooks classify parking spaces as empty or occupied. Place the `CNR-EXT-Patches-150x150` and `splits` folders from the [CNR Park dataset](http://cnrpark.it/) in the project directory.

- `project.ipynb`: Baseline CNN trained on parking-space images.
- `mobileNet_model.ipynb`: MobileNetV2 with a frozen feature extractor and a trained classifier.
- `mobileNet_augmented.ipynb`: MobileNetV2 classifier trained with image augmentation.
- `mobilenet_knn_mlp_comparison.ipynb`: Compares kNN and an MLP using frozen MobileNetV2 features. Selects k on a validation sample and evaluates both models on the full test split.

### Cropping tool

The [cropping tool](cropping-tool/README.md) labels parking spaces in lot images and exports the results for training data.

### Save model versions and evaluate PCV patches

Run the training cells in each notebook from the project directory. After training,
each notebook saves its model under `saved_models/<model>/`, overwriting that model's
previous saved files on each run.
The comparison notebook saves both its kNN and MLP. The baseline saves its best
validation-loss weights. Existing notebook results do not contain trained weights, so rerun training
to create these files. Keep the entire model folder, including `classifier.joblib`
for feature-based models. These artifacts are ignored by Git and must be copied
separately if sharing them.

Evaluate a saved model without the CNR dataset or retraining by opening
`evaluate_pcv.ipynb`. Set `MODEL_DIR` in the configuration cell to the model path
printed by its training notebook, then run all cells.

The evaluator reads `pcv-patches/labels.txt` (`filename label`, where 0 is empty
and 1 is occupied), prints classification metrics and displays a confusion matrix. Change
`DATASET_DIR` for another folder in the same format. Only load model folders from
trusted sources: sklearn artifacts use Python pickle. Use the same scikit-learn
version for saving and loading.

## Run the final comparison

From `code/`:

```sh
python -m pip install -r requirements-evaluation.txt
```

Open `final_evaluation.ipynb` and run all cells. It uses the checkpoints in `saved_models/`; they can be downloaded from the [shared models folder](https://drive.google.com/drive/folders/1Luj5b_KyDsa5IKxXH9-8uOVM18vSN17H). Install `ipykernel` if a notebook kernel is needed.

Local CNR data and old files are in `../scratch/`. That folder and the model checkpoints are ignored by Git. Submit the local `code/` folder and the written report separately.
