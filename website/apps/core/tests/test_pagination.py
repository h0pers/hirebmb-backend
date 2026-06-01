from apps.core.api.pagination import StandardPagination


def test_default_page_size():
    assert StandardPagination.page_size == 100


def test_page_size_query_param():
    assert StandardPagination.page_size_query_param == "page_size"


def test_max_page_size_cap():
    assert StandardPagination.max_page_size == 500
