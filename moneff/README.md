# PERSONALIZED EXPENSE TRACKER APP
## Video Demo:  <https://youtu.be/ftVpLgEdiIM>
## Description:

Once registered, users can add either income or expense into the app. The information of these inputs is reflected on the Home page. There are three main toggles: Overall, Income, and Expense.

- **Overall**: Provides a comparison between total income, total expenses, and net balance, including actual amounts and percentages.
- **Categories**: When adding inputs, users specify categories for their income or expense. For expenses, users can also specify the type: Need, Want, or Savings.
- **History**: Allows users to view past transactions and delete records they no longer need individually.
- **Category Management**: Users can customize categories by:
  - Adding, deleting, or changing (renaming) categories.
  - Integrating multiple categories into one, with all historical records and statistics updated.

When deleting a category, users can choose to:
1. Delete the category along with all associated history (removing the data from calculations).
2. Keep historical records intact for calculations, even after category deletion.

### File Structure

- `app.py`: The main application logic, including routing and backend functionality.
- `helpers.py`: Contains helper functions used throughout the application. The file was provided by CS50. `apology()` handles error cases, `login_required()` redirect to the `/login` route if not logged in, and `usd()` format amounts of money.
- `templates/`: HTML templates styled with Bootstrap and custom CSS. Some templates (e.g., `input.html`, `delete_categories.html`) include JavaScript for AJAX application.
- `static/styles.css`: Custom styles for overriding and enhancing Bootstrap's default styles.
- `money.db`: SQLite database for storing users, transactions, and custom categories.
- `README.md`: Documentation for the project.

### Design Choices
- **Database Design**: I chose SQLite for simplicity and created multiple tables to utilize the relational model to store information about the users. Even though SQLite offers fewer types of queries compared to more complex database management systems, I find it easier to work with as it is offered by CS50x.
- **UI Framework**: I mainly used Bootstrap but also wrote custom CSS to practice my styling skills and have a better control over the pages.
- **Authentication**: I considered OAuth for login but implemented a simpler username/password system to avoid complexity while focusing on core functionality.

#### Database Schema
- **`users`**: Store the ids, usernames, and hashed passwords of users.
- **`predefined_categories`**: Provide with new users a list of predefined categories for income and expense.
- **`users_categories`**: Store all of the categories for all of the users, containing ids, users, names, type (income/expense), and status (active/inactive). The status is used to aid the functionality of deleting categories while keeping history records.
- **`history`**: Links each transaction to a category and a user, storing details like type (income/expense), expense type (Need/Want/Savings), amount, and time (default of current date).
- **Rationale**:
	- Initially there was only 1 table of `categories`. However, I decided to allow users to customize their lists of categories.
  - I thought about creating a new table each time a user registered so that each user will have their own table of categories. However I figured this way is too complex and might be unmanageable.

### Future Improvements

1. **Custom Currency**: Allow users to set their preferred currency symbol and decimal format for `usd()` function.
2. **Automation**: Automate monthly budget tracking for improved user convenience.
3. **Search History**: Add a search function in History for easier navigation.
4. **Allow history deletion of a period**: This would make it easier to users to delete many records at the same time.
5. **Google Sign-In**: Enable third-party authentication to streamline the registration process.
6. **Change the design**: I know this project is messy in terms of design, I will definitely change it in the near future.

## Acknowledgments
- **CS50x Team**: Special thanks to Professor David J. Malan and the entire CS50x team for designing an amazing course that leads to this project.
- **Libraries and Tools**: This project utilized SQLite and Bootstrap. Their documentation and features greatly simplified the development process.
- **Online Resources**: Thanks to Stack Overflow, W3Schools, and the CS50's dbb for troubleshooting and learning new concepts.



