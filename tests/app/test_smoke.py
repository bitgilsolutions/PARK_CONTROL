def test_paquete_importable():
    import parkcontrol_app
    assert parkcontrol_app.__version__ == "3.0.0-dev"
