## Data 4620 Final Project

Members: Ashley Navos, Ellie Pearson, Julia Lu, Nick Carboni

The notebooks classify parking spaces as empty or occupied. Place the `CNR-EXT-Patches-150x150` and `splits` folders from the [CNR Park dataset](http://cnrpark.it/) in the project directory.

- `project.ipynb`: Baseline CNN trained on parking-space images.
- `mobileNet_model.ipynb`: MobileNetV2 with a frozen feature extractor and a trained classifier.
- `mobileNet_augmented.ipynb`: MobileNetV2 classifier trained with image augmentation.
- `mobilenet_knn_mlp_comparison.ipynb`: Compares kNN and an MLP using frozen MobileNetV2 features. Selects k on a validation sample and evaluates both models on the full test split.

### Cropping tool

The [cropping tool](cropping-tool/README.md) labels parking spaces in lot images and exports the results for training data.
