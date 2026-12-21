def train_binary_pathway(pathway):

    print("\n" + "=" * 72)
    print(f"TRAINING PATHWAY {pathway} | SEED 42")
    print("=" * 72)

    pathway_name = f"{pathway}_seed_42"

    model_dir = (
        PILOT_PATHS["models"] / pathway_name
    )

    assert not model_dir.exists()

    model_dir.mkdir(exist_ok=False)

    reset_training_seed(PILOT_SEED)

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        revision=MODEL_REVISION,
        config=copy.deepcopy(binary_config),
        trust_remote_code=False
    )

    assert model.config.num_labels == 2

    assert model.config.id2label == {
        0: "negative",
        1: "positive"
    }

    assert model.config.label2id == {
        "negative": 0,
        "positive": 1
    }

    assert model.classifier.out_features == 2

    print("[PASS] EXPLICIT_BINARY_MODEL_CONFIGURATION")

    train_dataset = pathway_dataset(
        "train",
        pathway
    )

    validation_dataset = pathway_dataset(
        "validation",
        pathway
    )

    test_dataset = pathway_dataset(
        "test",
        pathway
    )

    args = build_training_arguments(
        model_dir / "trainer_output"
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_dataset,
        eval_dataset=validation_dataset,
        data_collator=data_collator,
        compute_metrics=binary_compute_metrics
    )

    started = time.time()

    train_output = trainer.train()

    actual_optimizer_steps = int(trainer.state.global_step)

    print("ACTUAL_OPTIMIZER_STEPS:", actual_optimizer_steps)

    assert actual_optimizer_steps == TOTAL_OPTIMIZER_STEPS, (
        "STOP: Actual optimizer steps differ from protocol."
    )

    elapsed_minutes = (
        time.time() - started
    ) / 60.0

    assert np.isfinite(
        train_output.training_loss
    ), "STOP: Non-finite training loss"

    # Save final model before test evaluation.

    final_model_dir = model_dir / "final_model"

    assert not final_model_dir.exists()

    trainer.save_model(
        str(final_model_dir)
    )

    tokenizer.save_pretrained(
        str(final_model_dir)
    )

    # Confirm essential model files exist.

    assert (
        final_model_dir / "config.json"
    ).is_file()

    weight_files = [
        p for p in final_model_dir.iterdir()
        if p.suffix in [".safetensors", ".bin"]
    ]

    assert len(weight_files) > 0

    print("[PASS] FINAL_MODEL_PERSISTED")

    validation_metrics = trainer.evaluate(
        eval_dataset=validation_dataset
    )

    test_output = trainer.predict(
        test_dataset
    )

    logits = test_output.predictions

    if isinstance(logits, tuple):
        logits = logits[0]

    probabilities = softmax_numpy(logits)

    assert probabilities.shape == (15385, 2)
    assert np.isfinite(probabilities).all()

    assert np.allclose(
        probabilities.sum(axis=1),
        1.0,
        atol=1e-6
    )

    expected_targets = split_frames["test"][
        "rating_binary_target"
        if pathway == "R"
        else "vader_binary_target"
    ].to_numpy()

    assert np.array_equal(
        test_output.label_ids,
        expected_targets
    ), "STOP: Test target alignment mismatch"

    predicted_classes = np.argmax(
        probabilities,
        axis=1
    )

    prediction_frame = pd.DataFrame({
        "row_id": split_frames["test"]["row_id"],
        "p_negative": probabilities[:, 0],
        "p_positive": probabilities[:, 1],
        "pred_class_id": predicted_classes,
        "target": expected_targets,
        "max_confidence": probabilities.max(axis=1),
        "entropy_nats": class_structure_entropy(
            probabilities
        )
    })

    assert prediction_frame["row_id"].is_unique

    prediction_path = (
        PILOT_PATHS["predictions"]
        / f"{pathway_name}_test_predictions.parquet"
    )

    assert not prediction_path.exists()

    prediction_frame.to_parquet(
        prediction_path,
        index=False
    )

    # Independent remote readback of predictions.

    prediction_remote = class_structure_verify_remote(
        prediction_path
    )

    report = classification_report(
        expected_targets,
        predicted_classes,
        labels=[0, 1],
        target_names=["negative", "positive"],
        output_dict=True,
        zero_division=0
    )

    matrix = confusion_matrix(
        expected_targets,
        predicted_classes,
        labels=[0, 1]
    )

    model_files = []

    for path in sorted(final_model_dir.rglob("*")):

        if path.is_file():

            model_files.append({
                "relative_path": str(
                    path.relative_to(PILOT_DIR)
                ),
                "sha256": sha256_file(path),
                "size": path.stat().st_size
            })

    training_record = {
        "pathway": pathway,
        "seed": PILOT_SEED,
        "model_revision": MODEL_REVISION,
        "elapsed_minutes": elapsed_minutes,
        "training_loss": float(
            train_output.training_loss
        ),
        "training_metrics": train_output.metrics,
        "validation_metrics": validation_metrics,
        "test_metrics": test_output.metrics,
        "classification_report": report,
        "confusion_matrix": matrix.tolist(),
        "prediction_remote": prediction_remote,
        "model_files": model_files,
        "log_history": trainer.state.log_history,
        "completed_utc": utc_now()
    }

    record_path = (
        PILOT_PATHS["logs"]
        / f"{pathway_name}_training_record.json"
    )

    save_json_verified(
        record_path,
        training_record
    )

    record_remote = class_structure_verify_remote(
        record_path
    )

    print("\n[PATHWAY RESULT]")

    print("PATHWAY:", pathway)
    print("TRAINING_MINUTES:", round(elapsed_minutes, 2))
    print("TRAINING_LOSS:", train_output.training_loss)
    print("TEST_ACCURACY:", report["accuracy"])
    print("TEST_MACRO_F1:", report["macro avg"]["f1-score"])
    print("NEGATIVE_F1:", report["negative"]["f1-score"])
    print("POSITIVE_F1:", report["positive"]["f1-score"])
    print("CONFUSION_MATRIX:", matrix.tolist())
    print("PREDICTION_FILE_ID:", prediction_remote["file_id"])
    print("PREDICTION_REMOTE_READBACK: PASS")

    del trainer
    del model

    gc.collect()
    torch.cuda.empty_cache()

    return {
        "probabilities": probabilities,
        "record": training_record,
        "record_remote": record_remote
    }
