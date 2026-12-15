from flask import render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from . import transactions
from .. import db
from ..models.transaction_comment import TransactionComment
from ..models.transactions import Transaction
from ..models.purchases import Purchase
from sqlalchemy import and_

@transactions.route('/transaction/<int:transaction_id>/comments', methods=['GET'])
@login_required
def get_comments(transaction_id):
    """Get all comments for a specific transaction"""
    comments = TransactionComment.query.filter_by(transaction_id=transaction_id).order_by(TransactionComment.created_at.desc()).all()
    return jsonify([comment.to_dict() for comment in comments])

@transactions.route('/transaction/<int:transaction_id>/comments', methods=['POST'])
@login_required
def add_comment(transaction_id):
    """Add a new comment to a transaction"""
    content = request.json.get('content')
    if not content:
        return jsonify({'error': 'Comment content is required'}), 400
    
    transaction = Transaction.query.get_or_404(transaction_id)
    
    comment = TransactionComment(
        content=content,
        transaction_id=transaction_id,
        user_id=current_user.id
    )
    
    db.session.add(comment)
    db.session.commit()
    
    return jsonify(comment.to_dict()), 201

@transactions.route('/transaction/<int:transaction_id>/comments/<int:comment_id>', methods=['PUT'])
@login_required
def update_comment(transaction_id, comment_id):
    """Update an existing comment"""
    comment = TransactionComment.query.get_or_404(comment_id)
    
    if comment.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    content = request.json.get('content')
    if not content:
        return jsonify({'error': 'Comment content is required'}), 400
    
    comment.content = content
    db.session.commit()
    
    return jsonify(comment.to_dict())

@transactions.route('/transaction/<int:transaction_id>/comments/<int:comment_id>', methods=['DELETE'])
@login_required
def delete_comment(transaction_id, comment_id):
    """Delete a comment"""
    comment = TransactionComment.query.get_or_404(comment_id)
    
    if comment.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    db.session.delete(comment)
    db.session.commit()
    
    return '', 204

@transactions.route('/transactions/by-category/<int:category_id>')
@login_required
def transactions_by_category(category_id):
    """Get all transactions for a specific category"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    transactions = Transaction.query\
        .join(Purchase)\
        .filter(Purchase.category_id == category_id)\
        .filter(Transaction.user_id == current_user.id)\
        .order_by(Transaction.transaction_date.desc())\
        .paginate(page=page, per_page=per_page)
    
    return render_template('transactions/by_category.html',
                         transactions=transactions,
                         category_id=category_id)

@transactions.route('/transactions/by-user/<int:user_id>')
@login_required
def transactions_by_user(user_id):
    """Get all transactions for a specific user"""
    if not current_user.is_administrator() and current_user.id != user_id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # Get transactions with their comments
    transactions = Transaction.query\
        .filter_by(user_id=user_id)\
        .order_by(Transaction.transaction_date.desc())\
        .paginate(page=page, per_page=per_page)
    
    # Get user's comments with pagination
    comments_page = request.args.get('comments_page', 1, type=int)
    comments_per_page = request.args.get('comments_per_page', 10, type=int)
    
    comments = TransactionComment.query\
        .join(Transaction)\
        .filter(Transaction.user_id == user_id)\
        .order_by(TransactionComment.created_at.desc())\
        .paginate(page=comments_page, per_page=comments_per_page)
    
    return render_template('transactions/by_user.html',
                         transactions=transactions,
                         comments=comments,
                         user_id=user_id)

@transactions.route('/transaction/comments/batch-delete', methods=['POST'])
@login_required
def batch_delete_comments():
    """Delete multiple comments in a single request"""
    comment_ids = request.json.get('comment_ids', [])
    if not comment_ids:
        return jsonify({'error': 'No comment IDs provided'}), 400
    
    # Get all comments that belong to the current user
    comments = TransactionComment.query.filter(
        and_(
            TransactionComment.id.in_(comment_ids),
            TransactionComment.user_id == current_user.id
        )
    ).all()
    
    if not comments:
        return jsonify({'error': 'No valid comments found'}), 404
    
    # Delete all found comments
    for comment in comments:
        db.session.delete(comment)
    
    db.session.commit()
    
    return jsonify({
        'message': f'Successfully deleted {len(comments)} comments',
        'deleted_count': len(comments)
    }) 