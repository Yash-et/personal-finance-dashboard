import streamlit as st

from src.database import SessionLocal
from src.services.categories import CategoryService


def render_category_section(
    service: CategoryService,
    category_type: str,
) -> None:
    st.subheader(f"{category_type.title()} Categories")

    categories = service.list_categories(category_type)

    if not categories:
        st.info("No categories found.")
        return

    for category in categories:
        with st.container(border=True):
            col1, col2, col3 = st.columns([3, 1, 1])

            with col1:
                st.write(
                    f"**{category.name}**"
                    + (" · Built-in" if category.is_default else " · Custom")
                )

            if not category.is_default:
                with col2:
                    if st.button(
                        "Edit",
                        key=f"edit_category_{category.id}",
                    ):
                        st.session_state["editing_category_id"] = category.id

                with col3:
                    if st.button(
                        "Delete",
                        key=f"delete_category_{category.id}",
                    ):
                        try:
                            service.delete_category(category.id)
                            st.success(f"{category.name} deleted.")
                            st.rerun()
                        except ValueError as error:
                            st.error(str(error))


def render_category_form(service: CategoryService) -> None:
    st.subheader("Add Category")

    with st.form("add_category_form", clear_on_submit=True):
        name = st.text_input("Category Name")
        category_type = st.selectbox(
            "Category Type",
            options=["expense", "income"],
            format_func=str.title,
        )

        submitted = st.form_submit_button("Add Category")

        if submitted:
            try:
                category = service.create_category(name, category_type)
                st.success(f"Category '{category.name}' created.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))


def render_edit_category_form(service: CategoryService) -> None:
    category_id = st.session_state.get("editing_category_id")

    if category_id is None:
        return

    category = service.get_category(category_id)

    if category is None:
        st.session_state.pop("editing_category_id", None)
        return

    st.subheader(f"Edit Category: {category.name}")

    with st.form("edit_category_form"):
        updated_name = st.text_input(
            "New Category Name",
            value=category.name,
        )

        col1, col2 = st.columns(2)

        with col1:
            submitted = st.form_submit_button("Save Changes")

        with col2:
            cancelled = st.form_submit_button("Cancel")

        if submitted:
            try:
                service.update_category(category.id, updated_name)
                st.session_state.pop("editing_category_id", None)
                st.success("Category updated.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))

        if cancelled:
            st.session_state.pop("editing_category_id", None)
            st.rerun()


def render_categories() -> None:
    st.title("Category Management")
    st.caption("Organize your income and expenses.")

    with SessionLocal() as session:
        service = CategoryService(session)
        service.seed_default_categories()

        render_category_form(service)
        st.divider()
        render_edit_category_form(service)
        st.divider()

        income_col, expense_col = st.columns(2)

        with income_col:
            render_category_section(service, "income")

        with expense_col:
            render_category_section(service, "expense")


if __name__ == "__main__":
    render_categories()
