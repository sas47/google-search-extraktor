import pytest
from app import transform_apify_results

def test_transform_apify_results():
    mock_data = [{
        "organicResults": [{
            "title": "Testovací titulek",
            "websiteTitle": "Testovací titulek",
            "url": "https://example.com",
            "displayedUrl": "https://example.com",
            "description": "Popis stránky",
            "favicon": "https://www.google.com/s2/favicons?domain=https://example.com&sz=64"
        }]
    }]

    result = transform_apify_results(mock_data)
    
    assert len(result) == 1
    assert result[0]["title"] == "Testovací titulek"
    assert result[0]["websiteTitle"] == "Testovací titulek"
    assert result[0]["url"] == "https://example.com"
    assert result[0]["displayedUrl"] == "https://example.com"
    assert result[0]["snippet"] == "Popis stránky"
    assert result[0]["favicon"] == "https://www.google.com/s2/favicons?domain=https://example.com&sz=64"

def test_transform_empty_data():
    assert transform_apify_results([]) == []

def test_transform_missing_fields():
    mock_data = [{"organicResults": [{"title": "Bez popisu", "url": "https://test.cz"}]}]
    result = transform_apify_results(mock_data)
    assert result[0]["snippet"] == ""